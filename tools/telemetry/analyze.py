"""Analyze one server's telemetry archives without external dependencies."""
import argparse
from collections import Counter
import csv
import gzip
import json
import math
import os
from pathlib import Path
import re
import tempfile
from engagement import Engagements


def waypoints(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.reader(stream)
        count = int(next(rows)[0])
        nodes = []
        for row in rows:
            if not row:
                continue
            pos = tuple(map(float, row[0].split()))
            edges = set(map(int, row[1].split()))
            if len(pos) != 3 or not all(map(math.isfinite, pos)):
                raise ValueError('Invalid waypoint position')
            nodes.append((pos, edges))
        if len(nodes) != count or any(e < 0 or e >= count for _, edges in nodes for e in edges):
            raise ValueError('Invalid waypoint graph')
        return nodes


def analyze(directory, graph_dir, radius=128, max_gap=2500):
    maps = {}
    graphs = {}
    quality = Counter()
    previous = {}
    generation = None
    engagements = Engagements(max_gap)
    files = []
    for path in directory.glob('*.csv.gz'):
        match = re.fullmatch(r'(\d+)-(\d+)-[0-9a-f]{20}\.csv\.gz', path.name)
        if match:
            files.append((int(match[1]), int(match[2]), path))
    for gen, _, path in sorted(files):
        if gen != generation:
            previous.clear()
            engagements.reset()
            generation = gen
        with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
            for row in csv.DictReader(stream):
                try:
                    name = row['map']
                    mode = row['gametype']
                    if not re.fullmatch(r'[A-Za-z0-9_]+', name) or not re.fullmatch(r'[A-Za-z0-9_]+', mode):
                        raise ValueError('Invalid map or mode')
                    pos = tuple(int(row[k]) for k in ('x', 'y', 'z'))
                    speed = math.sqrt(sum(int(row[k])**2 for k in ('vx', 'vy', 'vz')))
                    timestamp = int(row['time_ms'])
                    segment = int(row['segment'])
                    connection = int(row['connection_id'])
                    life = int(row['life']) if row.get('life') else None
                    fire = int(row['recent_fire'])
                    stance = row['stance']
                    weapon = row['weapon_class']
                    if timestamp < 0 or connection < 1 or fire not in (0, 1) or stance not in ('stand', 'crouch', 'prone') or not weapon:
                        raise ValueError('Invalid sample')
                except (ValueError, KeyError, TypeError, OverflowError):
                    quality['invalid'] += 1
                    continue
                quality['accepted'] += 1
                stats = maps.setdefault((name, mode), dict(samples=0, speed_sum=0, firing=0, stance=Counter(), weapons=Counter(), edges=Counter(), matched=0, combat={}))
                stats['samples'] += 1
                stats['speed_sum'] += speed
                stats['firing'] += fire
                stats['stance'][stance] += 1
                stats['weapons'][weapon] += 1
                # Recent firing is a combat proxy, not proof of an engagement.
                if fire and re.fullmatch(r'[a-zA-Z0-9_]{1,32}', weapon) and weapon not in ('none', 'unknown'):
                    group = stats['combat'].setdefault(weapon, dict(samples=0, stance=Counter(), speed_sum=0, ads_samples=0, ads_sum=0))
                    group['samples'] += 1
                    group['stance'][stance] += 1
                    group['speed_sum'] += speed
                    try:
                        ads = int(row.get('ads_percent', ''))
                        if 0 <= ads <= 100:
                            group['ads_samples'] += 1
                            group['ads_sum'] += ads
                    except (ValueError, TypeError):
                        pass
                if name not in graphs:
                    file = graph_dir / (name + '_wp.csv')
                    try:
                        graphs[name] = waypoints(file) if file.is_file() else []
                    except (ValueError, IndexError, StopIteration):
                        graphs[name] = []
                        quality['invalid_graphs'] += 1
                nodes = graphs[name]
                key = (segment, connection, name, mode)
                engagements.observe(key, row, stats.setdefault('engagements', {}))
                # Only schema 2 can distinguish respawns reliably.
                if not nodes or life is None:
                    previous.pop(key, None)
                    quality['unusable_for_routes'] += 1
                    continue
                nearest = min(range(len(nodes)), key=lambda i: math.dist(pos, nodes[i][0]))
                if math.dist(pos, nodes[nearest][0]) > radius:
                    previous.pop(key, None)
                    quality['unmatched'] += 1
                    continue
                stats['matched'] += 1
                old = previous.get(key)
                previous[key] = (timestamp, life, nearest)
                if old and old[1] == life and 0 < timestamp - old[0] <= max_gap and old[2] != nearest:
                    if nearest in nodes[old[2]][1]:
                        stats['edges'][f'{old[2]}:{nearest}'] += 1
                    else:
                        quality['nonadjacent'] += 1
                # Bound tracking state across long sessions.
                if len(previous) > 4096:
                    previous.clear()
    result = []
    for (name, mode), stats in sorted(maps.items()):
        stats['mean_speed'] = round(stats.pop('speed_sum') / stats['samples'], 2)
        result.append(dict(map=name, gametype=mode, **stats))
    return dict(schema=1, archives=len(files), quality=dict(quality), maps=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path)
    parser.add_argument('waypoints', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--radius', type=int, default=128)
    parser.add_argument('--max-gap-ms', type=int, default=2500)
    args = parser.parse_args()
    if min(args.radius, args.max_gap_ms) < 1 or not args.archives.is_dir() or not args.waypoints.is_dir():
        parser.error('Provide existing directories and positive limits.')
    report = analyze(args.archives, args.waypoints, args.radius, args.max_gap_ms)
    # Replace a single report rather than accumulating reports on disk.
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=args.output.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(report, stream, indent=2)
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, args.output)
    finally:
        temp.unlink(missing_ok=True)
    print(f"Analyzed {report['archives']} archives.")


if __name__ == '__main__':
    main()
