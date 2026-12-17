"""Export validated learned route preferences for the GSC runtime."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
from analyze import waypoints


def deploy(model, graphs, output):
    if model.get('schema') != 1 or model.get('kind') != 'statistical-behaviour':
        raise ValueError('Unsupported model')
    pending = {}
    for profile in model['profiles']:
        name, mode = profile['map'], profile['gametype']
        if not all(re.fullmatch(r'[A-Za-z0-9_]+', s) for s in (name, mode)):
            raise ValueError('Invalid map or mode')
        combat = []
        for weapon, group in sorted(profile.get('combat', {}).items()):
            value = group['crouch_percent']
            if not re.fullmatch(r'[A-Za-z0-9_]{1,32}', weapon) or type(value) is not int or not 0 <= value <= 100 or type(group['samples']) is not int or group['samples'] < 100:
                raise ValueError('Invalid combat profile')
            combat.append(f'{weapon},{value}')
        if len(combat) > 64:
            raise ValueError('Too many combat classes')
        combat_name = f'{name}_{mode}_combat.csv'
        if combat_name in pending:
            raise ValueError('Duplicate combat profile')
        # Empty profiles replace obsolete combat data for this map/mode.
        pending[combat_name] = '\n'.join([f'BWCOMBAT1,{len(combat)}', *combat])
        if not profile['routes']:
            continue
        path = graphs / (name + '_wp.csv')
        if hashlib.sha256(path.read_bytes()).hexdigest() != profile['graph_sha256']:
            raise ValueError('Waypoint fingerprint mismatch: ' + name)
        graph = waypoints(path)
        rows = []
        for source, route in profile['routes'].items():
            a = int(source)
            if not 0 <= a < len(graph):
                raise ValueError('Invalid source')
            probabilities = {int(k): v for k, v in route['probabilities'].items()}
            if set(probabilities) != graph[a][1] or not probabilities or any(not math.isfinite(v) or not 0 <= v <= 1 for v in probabilities.values()) or abs(sum(probabilities.values()) - 1) > 0.001:
                raise ValueError('Invalid probabilities')
            for b, p in probabilities.items():
                # Only penalise less popular routes; never reduce base path cost.
                weight = round(100 * (max(probabilities.values()) - p))
                if weight:
                    coords = (*graph[a][0], *graph[b][0])
                    row = ','.join([str(a), str(b), str(weight), *(format(x, '.6f') for x in coords)])
                    rows.append((weight, row))
        rows.sort(reverse=True)
        lines = []
        for _, row in rows[:512]:
            if sum(len(x)+1 for x in lines) + len(row)+1 > 30000:
                break
            lines.append(row)
        filename = f'{name}_{mode}.csv'
        if filename in pending:
            raise ValueError('Duplicate profile')
        pending[filename] = '\n'.join([f'BWLEARN1,{len(graph)},{len(lines)}', *lines])
    output.mkdir(parents=True, exist_ok=True)
    for filename, payload in pending.items():
        temp = None
        try:
            with tempfile.NamedTemporaryFile(dir=output, delete=False) as stream:
                temp = Path(stream.name)
                stream.write(payload.encode('ascii'))
            os.replace(temp, output / filename)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
    return len(pending)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('waypoints', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        print('Exported profiles:', deploy(json.loads(args.model.read_text(encoding='utf-8')), args.waypoints, args.output))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'Export failed: {exc}\n')
