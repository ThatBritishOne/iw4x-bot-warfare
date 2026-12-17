"""Build causal, match-separated JSONL behaviour-cloning examples from telemetry archives."""
import argparse
import csv
import gzip
import hashlib
import json
import math
import re
from collections import Counter, OrderedDict
from pathlib import Path
import tempfile
import os

NAME = re.compile(r'(\d+)-(\d+)-[0-9a-f]{20}\.csv\.gz')


def angle_delta(a, b):
    return (b - a + 180) % 360 - 180


def optional(row, key):
    value = row.get(key, '')
    return int(value) if value not in ('', None) else None


def observation(row):
    result = {k: int(row[k]) for k in ('time_ms', 'x', 'y', 'z', 'vx', 'vy', 'vz', 'recent_fire')}
    result.update({k: row[k] for k in ('stance', 'weapon_class')})
    for k in ('life', 'ads_percent', 'on_ground', 'health', 'pitch_cd', 'yaw_cd', 'attack_pressed'):
        result[k] = optional(row, k)
    result['weapon'] = row.get('weapon') or None
    yaw = result['yaw_cd']
    if yaw is not None:
        a = math.radians(yaw / 100)
        result['forward_velocity'] = round(result['vx'] * math.cos(a) + result['vy'] * math.sin(a), 4)
        result['right_velocity'] = round(result['vx'] * math.sin(a) - result['vy'] * math.cos(a), 4)
    else:
        result['forward_velocity'] = result['right_velocity'] = None
    return result


def transition(a, b, max_gap):
    dt = b['time_ms'] - a['time_ms']
    if not 0 < dt <= max_gap or a['life'] is None or a['life'] != b['life']:
        return None
    seconds = dt / 1000
    if math.dist([a[k] for k in ('x','y','z')], [b[k] for k in ('x','y','z')]) / seconds > 1000:
        return None
    target = {k: b[k] for k in ('stance', 'ads_percent', 'recent_fire', 'attack_pressed', 'forward_velocity', 'right_velocity', 'on_ground')}
    for axis in ('pitch', 'yaw'):
        key = axis + '_cd'
        target[axis + '_rate'] = round(angle_delta(a[key]/100, b[key]/100)/seconds, 4) if a[key] is not None and b[key] is not None else None
    target['weapon_switch'] = int(a['weapon'] != b['weapon']) if a['weapon'] and b['weapon'] else None
    return target


def split_for(group):
    n = int(hashlib.sha256(group.encode()).hexdigest()[:8], 16) % 100
    return 'train' if n < 80 else 'validation' if n < 90 else 'test'


def build(archives, output, max_gap=1500, cohort="human"):
    files = []
    for path in Path(archives).glob('*.csv.gz'):
        match = NAME.fullmatch(path.name)
        if match:
            files.append((int(match[1]), int(match[2]), path))
    if not files:
        raise ValueError('No recognised telemetry archives found')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    maps = Counter()
    groups = {s: set() for s in ('train','validation','test')}
    previous = OrderedDict()
    generation = None
    with tempfile.TemporaryDirectory(dir=output) as temp:
        paths = {s: Path(temp) / (s + '.jsonl') for s in groups}
        handles = {s: p.open('w', encoding='utf-8') for s,p in paths.items()}
        try:
            for gen, _, path in sorted(files):
                if gen != generation:
                    previous.clear()
                    generation = gen
                with gzip.open(path, 'rt', encoding='utf-8', newline='') as source:
                    for row in csv.DictReader(source):
                        counts['rows'] += 1
                        if (row.get('cohort') or 'human') != cohort:
                            counts['excluded_cohort'] += 1
                            continue
                        try:
                            obs = observation(row)
                            if cohort in ("baseline", "learned"):
                                obs["personality"] = optional(row, "personality")
                                obs["skill"] = optional(row, "skill")
                            group = f"{gen}:{int(row['segment'])}:{row['map']}:{row['gametype']}"
                            key = (group, int(row['connection_id']))
                        except (ValueError, KeyError, TypeError):
                            counts['invalid'] += 1
                            previous.clear()
                            continue
                        counts['schema3' if obs['yaw_cd'] is not None else 'schema2' if obs['life'] is not None else 'schema1'] += 1
                        maps[row['map']] += 1
                        old = previous.pop(key, None)
                        previous[key] = obs
                        if len(previous) > 4096:
                            previous.popitem(last=False)
                        if old is None:
                            continue
                        target = transition(old, obs, max_gap)
                        if target is None:
                            counts['discontinuities'] += 1
                            continue
                        split = split_for(group)
                        groups[split].add(group)
                        example = dict(group=group, map=row['map'], gametype=row['gametype'], dt_ms=obs['time_ms']-old['time_ms'], features=old, targets=target)
                        handles[split].write(json.dumps(example, allow_nan=False, separators=(',', ':'))+'\n')
                        counts[split] += 1
        finally:
            for handle in handles.values():
                handle.close()
        report = dict(cohort=cohort, counts=dict(counts), maps=dict(maps), archives=len(files), groups={s:len(g) for s,g in groups.items()}, max_gap_ms=max_gap, warnings=[f'No examples in {s}' for s in groups if not counts[s]])
        report_path = Path(temp)/'report.json'
        report_path.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        for p in [*paths.values(), report_path]:
            os.replace(p, output/p.name)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives')
    parser.add_argument('output')
    parser.add_argument('--max-gap-ms', type=int, default=1500)
    parser.add_argument('--cohort', choices=['human', 'baseline', 'learned'], default='human')
    args = parser.parse_args()
    if not 1 <= args.max_gap_ms <= 5000:
        parser.error('--max-gap-ms must be 1–5000')
    print(json.dumps(build(args.archives, args.output, args.max_gap_ms, args.cohort), indent=2))
