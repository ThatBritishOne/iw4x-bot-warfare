"""Offline, bounded replay of explicitly selected bot decision snapshots."""
import argparse
import json
import re
from collections import deque, Counter
from pathlib import Path

from visualize import asset
from context import summarise

FIELDS = ('time', 'id', 'life', 'x', 'y', 'z', 'yaw', 'profile', 'skill',
          'dot', 'range', 'state', 'visible_ms', 'attack', 'air', 'roof',
          'holding', 'streak', 'enemy_streak', 'goal', 'gx', 'gy', 'gz', 'cold')
TOKEN = re.compile(r'[A-Za-z0-9_]+\Z')


def read(lines, limit=1800):
    rows = deque(maxlen=limit)
    rejected = total = 0
    # Match markers prevent joining identical IDs across map reloads.
    segment = 0
    last = None
    for line in lines:
        if 'BWTELEMETRY|' in line and '|start|' in line:
            segment += 1
            last = None
        _, marker, payload = line.partition('BWTRACE|')
        if not marker:
            continue
        try:
            ver, name, mode, *raw = payload.strip().split('|')
            if ver != '1' or len(raw) != len(FIELDS) or not all(
                    len(v) <= 64 and TOKEN.fullmatch(v) for v in (name, mode)):
                raise ValueError()
            row = dict(zip(FIELDS, map(int, raw)))
            if (not 0 <= row['time'] <= 2**31-1 or not 1 <= row['id'] <= 2**31-1
                or row['life'] < 0 or not -1001 <= row['dot'] <= 1000
                or not -1 <= row['range'] <= 15000 or abs(row['yaw']) > 36000
                or row['profile'] not in range(-1, 7) or row['skill'] not in range(1, 8)
                or row['state'] not in range(3) or row['air'] not in range(4)
                or row['visible_ms'] < -1 or row['streak'] < 0 or row['enemy_streak'] < -1
                or any(row[k] not in (0, 1) for k in ('attack','roof','holding','goal','cold'))
                or any(abs(row[k]) > 131072 for k in ('x','y','z','gx','gy','gz'))):
                raise ValueError()
            if last and ((name,mode) != last[:2] or row['time'] < last[2]):
                segment += 1
            last = (name,mode,row['time'])
            row.update(map=name, mode=mode, segment=segment)
            rows.append(row)
            total += 1
        except (ValueError, TypeError):
            rejected += 1
    return list(rows), dict(accepted=total, rejected=rejected, retained=len(rows))


def render(log, output, minimaps=None, limit=1800, context=None):
    with Path(log).open(encoding='utf-8', errors='replace') as source:
        rows, counts = read(source, limit)
    if not rows:
        raise ValueError('No valid BWTRACE records; enable a specific bot trace first.')
    backgrounds = {}
    # Keep standalone reports reasonably sized, fallback to a grid.
    for name in list(dict.fromkeys(r['map'] for r in reversed(rows)))[:4]:
        try:
            bg = asset(minimaps, name)
            if bg and bg[2] and len(bg[3]) <= 4*1024*1024:
                backgrounds[name] = bg
        except (OSError, ValueError, KeyError, TypeError):
            pass
    context_groups = []
    if context:
        selected = {(r['map'], r['mode']) for r in rows}
        context_groups = [g for g in summarise(context)['groups'] if (g['map'], g['gametype']) in selected]
    payload = json.dumps(dict(rows=rows, counts=counts, backgrounds=backgrounds, human=context_groups),
                         separators=(',', ':')).replace('<','\\u003c')
    template = Path(__file__).with_name('decision_report.html').read_text(encoding='utf-8')
    Path(output).write_text(template.replace('/*DATA*/', payload), encoding='utf-8')
    return counts


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('log'); p.add_argument('output')
    p.add_argument('--minimaps'); p.add_argument('--context', help='Optional private human context archive directory'); p.add_argument('--limit', type=int, default=1800)
    a = p.parse_args()
    if not 1 <= a.limit <= 10000:
        p.error('limit must be 1–10000')
    print(json.dumps(render(a.log, a.output, a.minimaps, a.limit, a.context), indent=2))
