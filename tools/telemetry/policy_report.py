"""Summarise BWPOLICY diagnostics without importing PyTorch or telemetry."""
import argparse
import json
from pathlib import Path

ACTIONS = ('crouch', 'sprint', 'ads', 'turn')
SCOPES = ('global_class', 'mode_class', 'map_class', 'global_all')


def report(lines):
    groups = {}
    rejected = 0
    for line in lines:
        _, marker, payload = line.partition('BWPOLICY|')
        if not marker:
            continue
        try:
            kind, *fields = payload.strip().split('|')
            values = dict(field.split('=', 1) for field in fields)
            key = tuple(values[k] for k in ('id', 'map', 'mode', 'influence'))
            if len(fields) != len(values) or not all(key):
                raise ValueError('invalid identity')
            if kind == 'load':
                status = {k: values[k] for k in ('global', 'mode_rows', 'map_rows')}
                if any(v not in ('missing', 'invalid') and not 1 <= int(v) <= 64
                       for v in status.values()):
                    raise ValueError('invalid scope status')
            elif kind == 'minute':
                actions = {k: tuple(map(int, values[k].split(','))) for k in ACTIONS}
                scopes = [int(values[f'scope{i}']) for i in range(4)]
                for hit, miss, change in actions.values():
                    if min(hit, miss, change) < 0 or change > hit:
                        raise ValueError('invalid counts')
                if min(scopes) < 0 or sum(scopes) != sum(v[0] for v in actions.values()):
                    raise ValueError('inconsistent scope counts')
            else:
                raise ValueError('unknown record')
        except (ValueError, KeyError):
            rejected += 1
            continue
        group = groups.setdefault(key, dict(zip(('id', 'map', 'mode', 'influence'), key)))
        if 'minutes' not in group:
            group.update(minutes=0, loads=0, last_load=None,
                         actions={k: dict(hits=0, misses=0, changed=0) for k in ACTIONS},
                         scopes=dict.fromkeys(SCOPES, 0))
        if kind == 'load':
            group['loads'] += 1
            group['last_load'] = status
        else:
            group['minutes'] += 1
            for k, counts in actions.items():
                for field, value in zip(('hits', 'misses', 'changed'), counts):
                    group['actions'][k][field] += value
            for k, value in zip(SCOPES, scopes):
                group['scopes'][k] += value
    return {'groups': list(groups.values()), 'rejected': rejected}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    args = parser.parse_args()
    with args.log.open(encoding='utf-8', errors='replace') as source:
        print(json.dumps(report(source), indent=2))
