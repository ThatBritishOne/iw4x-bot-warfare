"""Descriptive, matched-cohort telemetry comparison; standard library only."""
import argparse
import html
import json
import math
from collections import Counter, defaultdict
from pathlib import Path


def metrics(row):
    f = row['features']
    speed = math.hypot(f['vx'], f['vy'])
    yield 'Speed', int(speed // 50)
    yield 'Stationary', speed < 32
    yield 'Coverage', (f['x'] // 128, f['y'] // 128)
    yield 'Stance', f['stance']
    if f.get('ads_percent') is not None:
        yield 'ADS', min(4, max(0, f['ads_percent'] // 25))
    if f.get('recent_fire') is not None:
        yield 'Recent firing', f['recent_fire']


def load(root, cohort, splits):
    root = Path(root)
    report = json.loads((root / 'report.json').read_text(encoding='utf-8'))
    if report.get('cohort', 'human') != cohort:
        raise ValueError(f'{root}: expected {cohort} cohort')
    data = defaultdict(lambda: defaultdict(Counter))
    groups = defaultdict(lambda: defaultdict(set))
    for split in splits:
        with (root / (split + '.jsonl')).open(encoding='utf-8') as stream:
            for line in stream:
                r = json.loads(line)
                dt = r['dt_ms']
                if not 0 < dt <= 1500:
                    continue
                key = (r['map'], r['gametype'], r['features']['weapon_class'])
                for name, value in metrics(r):
                    data[key][name][value] += dt
                    groups[key][name].add(r['group'])
    return data, groups


def overlap(a, b):
    sa, sb = sum(a.values()), sum(b.values())
    if not sa or not sb:
        return None
    return 100 * sum(min(a[k] / sa, b[k] / sb) for k in a.keys() | b.keys())


def compare(human, before, after=None, min_seconds=30, min_groups=2, splits=('train','validation','test')):
    h, hg = load(human, 'human', splits)
    cohorts = {'baseline': load(before, 'baseline', splits)}
    if after:
        cohorts['learned'] = load(after, 'learned', splits)
    rows = []
    for key in sorted(h):
        for metric, hist in sorted(h[key].items()):
            row = dict(map=key[0], mode=key[1], weapon=key[2], metric=metric, human_seconds=sum(hist.values())/1000, human_groups=len(hg[key][metric]))
            for label, (data, groups) in cohorts.items():
                other = data.get(key, {}).get(metric, Counter())
                seconds = sum(other.values())/1000
                n = len(groups.get(key, {}).get(metric, set()))
                eligible = min(seconds, row['human_seconds']) >= min_seconds and min(n, row['human_groups']) >= min_groups
                row[label] = dict(seconds=seconds, groups=n, score=overlap(hist, other) if eligible else None)
            a, b = row['baseline']['score'], row.get('learned', {}).get('score')
            row['delta'] = b-a if a is not None and b is not None else None
            rows.append(row)
    return dict(rows=rows, min_seconds=min_seconds, min_groups=min_groups, splits=list(splits))


def render(report, output):
    def fmt(v):
        return '—' if v is None else f'{v:.1f}'
    def cell(r, cohort):
        v = r.get(cohort)
        if v is None:
            return '<td>Not collected</td>'
        return f'<td>{fmt(v["score"])}<small>{v["seconds"]:.1f}s / {v["groups"]} matches</small></td>'
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><title>Bot Warfare / Similarity</title><style>body{background:#101214;color:#ddd;font:14px Arial;margin:32px}a{color:#9ccaff}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:10px;border-bottom:1px solid #34383c}small{display:block;color:#aab2ba;margin-top:4px}select{background:#202428;color:#ddd;padding:8px}h1{font-size:22px}</style><h1>Bot Warfare / Similarity</h1><nav><a href="analytics.html">Heatmaps</a> · <a href="replay.html">Replay explorer</a></nav>']
    parts.append(f'<p>Distribution overlap (0–100). Minimum {report["min_seconds"]} observed seconds and {report["min_groups"]} matches per cohort and metric. Descriptive only; not a probability of human behaviour.</p><label>Map <select id="map"><option value="">All maps</option>')
    for m in sorted({r['map'] for r in report['rows']}):
        parts.append(f'<option>{html.escape(m)}</option>')
    parts.append('</select></label><table><thead><tr><th>Map / mode</th><th>Weapon</th><th>Metric</th><th>Human exposure</th><th>Baseline</th><th>Learned</th><th>Change (points)</th></tr></thead><tbody>')
    for r in report['rows']:
        parts.append(f'<tr data-map="{html.escape(r["map"], quote=True)}"><td>{html.escape(r["map"])} / {html.escape(r["mode"])}</td><td>{html.escape(r["weapon"])}</td><td>{html.escape(r["metric"])}</td><td>{r["human_seconds"]:.1f}s / {r["human_groups"]} matches</td>'+cell(r,'baseline')+cell(r,'learned')+f'<td>{fmt(r["delta"])}</td></tr>')
    parts.append('</tbody></table><script>document.querySelector("#map").onchange=e=>document.querySelectorAll("tbody tr").forEach(r=>r.hidden=!!e.target.value&&r.dataset.map!==e.target.value)</script></html>')
    Path(output).write_text(''.join(parts), encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('human'); p.add_argument('output'); p.add_argument('--before', required=True); p.add_argument('--after'); p.add_argument('--min-seconds', type=float, default=30); p.add_argument('--min-groups', type=int, default=2); p.add_argument('--test-only', action='store_true')
    a = p.parse_args()
    if not math.isfinite(a.min_seconds) or a.min_seconds <= 0 or a.min_groups < 1:
        p.error('Thresholds must be positive')
    report = compare(a.human, a.before, a.after, a.min_seconds, a.min_groups, ('test',) if a.test_only else ('train','validation','test'))
    render(report, a.output)
    Path(a.output).with_suffix('.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'Wrote {a.output}: {len(report["rows"])} matched metric rows (including insufficient data)')
