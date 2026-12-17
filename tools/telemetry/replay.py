"""Generate a standalone replay from raw telemetry archives (no server required)."""
import argparse
import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path
from dataset import NAME, observation
from visualize import asset


def collect(root, cohort, limit):
    groups = defaultdict(list)
    count = 0
    files = sorted((int(m[1]), int(m[2]), p) for p in Path(root).glob('*.csv.gz') if (m := NAME.fullmatch(p.name)))
    for gen, _, path in files:
        with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
            for row in csv.DictReader(stream):
                if (row.get('cohort') or 'human') != cohort:
                    continue
                try:
                    f = observation(row)
                    key = (gen, int(row['segment']), row['map'], row['gametype'])
                    f.update(id=int(row['connection_id']), personality=row.get('personality'), skill=row.get('skill'))
                except (ValueError, KeyError, TypeError):
                    continue
                groups[key].append(f)
                count += 1
                if count > limit:
                    raise ValueError('Replay sample limit exceeded; select a smaller archive snapshot or increase --limit')
    return groups


def predict(groups, checkpoint):
    import torch
    from train_model import model, encode, TARGETS, BINARY
    net = model()
    net.load_state_dict(torch.load(checkpoint, map_location='cpu', weights_only=True))
    net.eval()
    rows = [r for group in groups.values() for r in group if r['yaw_cd'] is not None]
    with torch.no_grad():
        for start in range(0, len(rows), 512):
            batch = rows[start:start+512]
            # Encode only current observations; dummy targets are never used by inference.
            x = [encode(dict(features=r, targets={'stance': 'stand'}, dt_ms=250))[0] for r in batch]
            for r, p in zip(batch, net(torch.tensor(x)).tolist()):
                if not all(math.isfinite(v) for v in p):
                    continue
                v = {k: (1/(1+math.exp(-max(-60,min(60,p[i])))) if k in BINARY else p[i]*scale) for i,(k,scale) in enumerate(TARGETS.items())}
                v['stance'] = ('stand','crouch','prone')[max(range(3), key=lambda i:p[len(TARGETS)+i])]
                r['prediction'] = v


def render(args):
    sessions=[]; maps={}
    for cohort, root in [('human',args.human),('baseline',args.before),('learned',args.after)]:
        if not root:
            continue
        groups=collect(root,cohort,args.limit)
        if args.model:
            predict(groups,args.model)
        for (gen,seg,m,mode), rows in sorted(groups.items()):
            rows.sort(key=lambda r:r['time_ms'])
            sessions.append(dict(cohort=cohort,map=m,mode=mode,group=f'{gen}:{seg}',rows=rows))
            if m not in maps:
                a=asset(args.minimaps,m)
                maps[m]=dict(w=a[0],h=a[1],matrix=a[2],uri=a[3]) if a else None
    if not sessions:
        raise ValueError('No matching replay samples')
    data=json.dumps(dict(sessions=sessions,maps=maps),allow_nan=False).replace('<','\\u003c')
    template=Path(__file__).with_name('replay.html').read_text(encoding='utf-8')
    Path(args.output).write_text(template.replace('/*DATA*/null',data),encoding='utf-8')
    print(f'Wrote {args.output}: {len(sessions)} sessions, {sum(len(s["rows"]) for s in sessions)} samples')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('human'); p.add_argument('output'); p.add_argument('--before'); p.add_argument('--after'); p.add_argument('--minimaps'); p.add_argument('--model'); p.add_argument('--limit',type=int,default=250000)
    render(p.parse_args())
