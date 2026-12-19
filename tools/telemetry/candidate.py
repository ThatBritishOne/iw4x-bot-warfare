"""Train and evaluate a versioned candidate without touching the game server."""
import argparse
import json
import math
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from prepare_training import SPLITS, digest, scan


def validate_dataset(root):
    root = Path(root)
    m = json.loads((root/'split_manifest.json').read_text(encoding='utf-8'))
    if m.get('version') != 1:
        raise ValueError('Unrecognised split manifest')
    if any(digest(root/(s+'.jsonl')) != m['files'][s] for s in SPLITS):
        raise ValueError('Dataset differs from frozen manifest')
    stats, hashes, assignments = scan(root)
    if hashes != m['group_hashes'] or assignments != m['assignment']:
        raise ValueError('Dataset group inventory differs from manifest')
    test = {g for g, split in assignments.items() if split == 'test'}
    if test & m['reference_group_hashes'].keys() or len(test) < max(3, m['minimum_groups']):
        raise ValueError('Independent reference holdout is missing or contaminated')
    if any(sum(s == split for s in assignments.values()) < 3 for split in SPLITS):
        raise ValueError('Require at least three groups per split for candidate evaluation')
    return m


def decision(groups):
    if len(groups) < 3:
        raise ValueError('At least three held-out groups are required')
    if any(not math.isfinite(g[k]['loss']) or g[k]['loss'] < 0 for g in groups for k in ('reference','candidate')):
        raise ValueError('Invalid held-out group loss')
    ref = mean(g['reference']['loss'] for g in groups)
    new = mean(g['candidate']['loss'] for g in groups)
    wins = sum(g['candidate']['loss'] < g['reference']['loss'] for g in groups)
    if not all(math.isfinite(x) for x in (ref, new)):
        raise ValueError('Non-finite evaluation')
    return dict(reference_loss=ref, candidate_loss=new, delta=new-ref,
                wins=wins, groups=len(groups),
                recommended_for_live_trial=(new < ref and wins > len(groups)/2))


def run(dataset, reference_checkpoint, output, epochs=40, patience=6, device='auto', threads=4):
    import torch
    from torch.utils.data import DataLoader, TensorDataset, WeightedRandomSampler
    from train_model import model, encode, load, loss, evaluate, NUM, CLASSES, TARGETS
    from export_model import export

    dataset, reference_checkpoint, output = map(Path, (dataset, reference_checkpoint, output))
    if not 1 <= epochs <= 1000 or patience < 1 or threads < 1:
        raise ValueError('Invalid training limits')
    if output.exists():
        raise ValueError('Use a new candidate version directory')
    m = validate_dataset(dataset)
    if device == 'auto':
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
    if device == 'cuda' and not torch.cuda.is_available():
        raise ValueError('CUDA unavailable; install a compatible PyTorch build locally or use --device cpu')
    torch.set_num_threads(threads)
    torch.manual_seed(42)
    if device == 'cuda':
        torch.cuda.manual_seed_all(42)
    ref = model().to(device)
    reference_hash = digest(reference_checkpoint)
    ref.load_state_dict(torch.load(reference_checkpoint, map_location=device, weights_only=True))
    if not all(torch.isfinite(p).all().item() for p in ref.parameters()):
        raise ValueError('Non-finite reference weights')
    tr, va = [load(dataset/(s+'.jsonl')) for s in ('train','validation')]
    net = model().to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=.001)
    group_ids = []
    with (dataset/'train.jsonl').open(encoding='utf-8') as f:
        group_ids = [json.loads(line)['group'] for line in f if line.strip()]
    frequencies = Counter(group_ids)
    typical = len(group_ids)/len(frequencies)
    # Tempered match weighting: avoid letting the longest matches dominate
    # without oversampling an extremely short group without a bound.
    weights = [max(.5,min(3.,math.sqrt(typical/frequencies[g]))) for g in group_ids]
    sampler = WeightedRandomSampler(weights,len(weights),replacement=True,
                                    generator=torch.Generator().manual_seed(42))
    loader = DataLoader(tr,batch_size=256,sampler=sampler)
    def group_data(split):
        grouped = defaultdict(list)
        with (dataset/(split+'.jsonl')).open(encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    row = json.loads(line)
                    grouped[row['group']].append(encode(row))
        result = {}
        for group, rows in sorted(grouped.items()):
            x,y,mask,stance = zip(*rows)
            result[group] = TensorDataset(torch.tensor(x),torch.tensor(y),
                                          torch.tensor(mask),torch.tensor(stance))
        return result
    validation_groups = group_data('validation')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/'candidate'
        stage.mkdir()
        best, best_epoch, history = float('inf'), 0, []
        for epoch in range(1, epochs+1):
            net.train()
            for x,y,mask,stance in loader:
                x,y,mask,stance = [v.to(device) for v in (x,y,mask,stance)]
                opt.zero_grad()
                value = loss(net(x),y,mask,stance)
                if not torch.isfinite(value).item():
                    raise ValueError('Non-finite training loss')
                value.backward()
                opt.step()
            val = mean(evaluate(net,data,device)['loss'] for data in validation_groups.values())
            if not math.isfinite(val):
                raise ValueError('Non-finite validation loss')
            history.append(val)
            print(f'Epoch {epoch}: validation loss {val:.6f}', flush=True)
            if val < best:
                best, best_epoch = val, epoch
                torch.save(net.state_dict(),stage/'model.pt')
            elif epoch-best_epoch >= patience:
                break
        net.load_state_dict(torch.load(stage/'model.pt',map_location=device,weights_only=True))
        # Test predictions are made only after validation has selected the checkpoint.
        # Compare both models on the identical encoded examples in each group.
        results = []
        for group, data in group_data('test').items():
            results.append(dict(group=group, rows=len(data), reference=evaluate(ref,data,device),
                                candidate=evaluate(net,data,device)))
        comparison = decision(results)
        # Preserve compatibility with the existing local replay/export/dashboard.
        te = load(dataset/'test.jsonl')
        report = dict(validation=evaluate(net,va,device), test=evaluate(net,te,device),
                      validation_history=history, features=NUM, categories=CLASSES, targets=TARGETS,
                      seed=42, best_epoch=best_epoch, device=device,
                      validation_selection="equal_group_loss", selection_validation_loss=best, sampling="bounded_inverse_sqrt_group_size")
        comparison.update(reference_sha256=reference_hash, candidate_sha256=digest(stage/'model.pt'),
                          split_sha256=digest(dataset/'split_manifest.json'), per_group=results,
                          reference_test=evaluate(ref,te,device),
                          caveat='Offline prediction loss only; not evidence of in-game improvement. Reference exposure is operator-supplied.')
        (stage/'metrics.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        (stage/'comparison.json').write_text(json.dumps(comparison,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        (stage/'split_manifest.json').write_bytes((dataset/'split_manifest.json').read_bytes())
        profiles = export(stage/'model.pt', dataset, stage/'profiles')
        if digest(reference_checkpoint) != reference_hash or any(digest(dataset/(s+'.jsonl')) != m['files'][s] for s in SPLITS):
            raise ValueError('Reference or dataset changed during training')
        if digest(dataset/'split_manifest.json') != comparison['split_sha256']:
            raise ValueError('Split manifest changed during training')
        version = dict(version=output.name, candidate_sha256=comparison['candidate_sha256'],
                       reference_sha256=reference_hash, split_sha256=comparison['split_sha256'],
                       files={str(p.relative_to(stage)).replace('\\','/'):digest(p)
                              for p in stage.rglob('*') if p.is_file()},
                       profiles=len(profiles['profiles']), status='candidate')
        (stage/'version.json').write_text(json.dumps(version,indent=2)+'\n',encoding='utf-8')
        stage.rename(output)
    return {k:v for k,v in comparison.items() if k not in ('per_group','reference_test')}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('dataset')
    p.add_argument('reference_checkpoint')
    p.add_argument('output')
    p.add_argument('--epochs',type=int,default=40)
    p.add_argument('--patience',type=int,default=6)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto')
    a = p.parse_args()
    print(json.dumps(run(a.dataset,a.reference_checkpoint,a.output,a.epochs,a.patience,a.device,a.threads),indent=2))
