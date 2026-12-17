"""Distil trained behaviour heads into bounded hierarchical BWPOLICY1 profiles."""
import argparse
import hashlib
import math
import json
import os
import re
import tempfile
from collections import defaultdict
from pathlib import Path

import torch
from train_model import encode, model, TARGETS


def export(checkpoint, dataset, output, minimum=100):
    checkpoint, dataset, output = map(Path, (checkpoint, dataset, output))
    if minimum < 100:
        raise ValueError('Minimum must be at least 100')
    report = json.loads((dataset / 'report.json').read_text())
    if report.get('cohort', 'human') != 'human':
        raise ValueError('Human dataset required')
    net = model()
    net.load_state_dict(torch.load(checkpoint, map_location='cpu', weights_only=True))
    net.eval()
    if not all(torch.isfinite(p).all().item() for p in net.parameters()):
        raise ValueError('Non-finite model weights')
    sums = defaultdict(lambda: [0.0] * 5)
    counts = defaultdict(int)
    groups = defaultdict(set)
    with torch.no_grad(), (dataset / 'train.jsonl').open() as source:
        for line in source:
            row = json.loads(line)
            f = row['features']
            if not f.get('recent_fire') or f.get('stance') == 'prone' or f.get('on_ground') != 1:
                continue
            if not 200 <= row['dt_ms'] <= 500:
                continue
            key = (row['map'], row['gametype'], f['weapon_class'])
            if not all(re.fullmatch(r'[a-z0-9_]{1,64}', k) for k in key):
                continue
            x = encode(row)[0]
            pred = net(torch.tensor(x, dtype=torch.float32))
            stance = pred[len(TARGETS):].softmax(0)
            if not torch.isfinite(stance).all():
                raise ValueError('Non-finite prediction')
            values = [float(stance[1]), min(1, math.hypot(float(pred[0]), float(pred[1]))), min(1, max(0, float(pred[4]))), min(1, max(abs(float(pred[2])), abs(float(pred[3])))), float(stance[0])]
            if not all(math.isfinite(v) for v in values):
                raise ValueError('Non-finite prediction')
            if key[2] == 'none':
                continue
            for scope in (key, ('all', key[1], key[2]), ('all', 'all', key[2]), ('all', 'all', 'all')):
                for i, value in enumerate(values):
                    sums[scope][i] += value
                counts[scope] += 1
                groups[scope].add(row['group'])
    profiles = defaultdict(dict)
    for key, count in sorted(counts.items()):
        if count >= minimum and len(groups[key]) >= 2:
            profiles[key[:2]][key[2]] = [round(100 * v / count) for v in sums[key]]
    if not profiles:
        raise ValueError('Insufficient eligible training samples across matches: ' + json.dumps({ '/'.join(k): [v, len(groups[k])] for k,v in counts.items()}))
    if output.exists() and any(output.iterdir()):
        raise ValueError('Use a new empty output directory to avoid mixing model versions')
    output.mkdir(parents=True, exist_ok=True)
    manifest = {'checkpoint_sha256': hashlib.sha256(checkpoint.read_bytes()).hexdigest(), 'minimum': minimum, 'profiles': {}}
    for (mapname, mode), values in profiles.items():
        name = f'{mapname}_{mode}_policy.csv'
        if len(values) > 64:
            raise ValueError('Too many weapon classes')
        content = f'BWPOLICY1,{len(values)}\n' + '\n'.join(k + ',' + ','.join(map(str,v)) for k,v in sorted(values.items()))
        with tempfile.NamedTemporaryFile(dir=output, mode='w', delete=False, newline='\n') as tmp:
            tmp.write(content)
        os.replace(tmp.name, output / name)
        manifest['profiles'][name] = {k: {'preferences': v, 'samples': counts[mapname,mode,k], 'groups': len(groups[mapname,mode,k])} for k,v in values.items()}
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return manifest


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkpoint'); p.add_argument('dataset'); p.add_argument('output')
    p.add_argument('--minimum', type=int, default=100)
    a = p.parse_args()
    print(json.dumps(export(a.checkpoint, a.dataset, a.output, a.minimum), indent=2))
