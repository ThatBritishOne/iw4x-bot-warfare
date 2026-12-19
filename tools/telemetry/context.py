"""Export and summarise opt-in Phase 12 context, independently of existing models."""
import argparse
import csv
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

FIELDS = ['segment', 'map', 'gametype', 'time_ms', 'connection_id', 'life',
          'streak', 'air_threat', 'cold_blooded', 'roof', 'speed', 'stance', 'ads_percent']
TOKEN = re.compile(r'[a-zA-Z0-9_]{1,64}\Z')


def export_context(source, destination, initial_context='', initial_segment=0):
    writer = csv.writer(destination)
    writer.writerow(FIELDS)
    segment = initial_segment
    context = initial_context.split('|')[2:] if initial_context else None
    accepted = rejected = 0
    for line in source:
        marker = line.partition('BWTELEMETRY|')[2].strip().split('|')
        if len(marker) == 4 and marker[0] in ('1', '2', '3') and marker[1] == 'start':
            context = marker[2:]
            segment += 1
            continue
        _, found, payload = line.partition('BWCONTEXT|')
        if not found:
            continue
        p = payload.strip().split('|')
        try:
            if len(p) != 13 or p[0] != '1' or p[1:3] != context or not all(TOKEN.fullmatch(x) for x in p[1:3]):
                raise ValueError('bad context or schema')
            t, connection, life, streak, air, cold, roof, speed = map(int, p[3:11])
            ads = int(p[12])
            if min(t, connection, life, streak, speed) < 0 or connection == 0:
                raise ValueError('bad values')
            if air not in range(4) or cold not in (0, 1) or roof not in (0, 1) or not 0 <= ads <= 100:
                raise ValueError('invalid fields')
            if p[11] not in ('stand', 'crouch', 'prone') or speed > 100000:
                raise ValueError('invalid movement')
        except ValueError:
            rejected += 1
            continue
        writer.writerow([segment, *p[1:3], t, connection, life, streak, air, cold, roof, speed, p[11], ads])
        accepted += 1
    return accepted, rejected


def summarise(directory):
    """Descriptive sample-weighted rates, not causal effects or learned policy."""
    groups = defaultdict(lambda: [0, 0, 0, 0, 0])
    archives = sorted(Path(directory).rglob('*.csv.gz'))
    if not archives:
        raise ValueError('No context archives found')
    for archive in archives:
        with gzip.open(archive, 'rt', encoding='utf-8', newline='') as source:
            reader = csv.DictReader(source)
            if reader.fieldnames != FIELDS:
                raise ValueError(f'Not a context archive: {archive.name}')
            for row in reader:
                streak = int(row['streak'])
                bucket = '0-5' if streak < 6 else '6-11' if streak < 12 else '12+'
                key = (row['map'], row['gametype'], row['air_threat'], row['cold_blooded'], bucket)
                stats = groups[key]
                stats[0] += 1
                stats[1] += int(row['roof'])
                stats[2] += int(row['speed'])
                stats[3] += int(row['stance'] == 'crouch')
                stats[4] += int(row['ads_percent'])
    return {'archives': len(archives), 'groups': [
        dict(map=k[0], gametype=k[1], air_threat=int(k[2]), cold_blooded=int(k[3]),
             streak=k[4], samples=v[0], roof_fraction=v[1]/v[0],
             mean_speed=v[2]/v[0], crouch_fraction=v[3]/v[0], mean_ads_percent=v[4]/v[0])
        for k, v in sorted(groups.items())],
        'caveat': 'Descriptive samples only; roof traces are approximate, streaks are lifetime kills, and sample counts are not independent players or matches.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarise(args.directory), indent=2))
