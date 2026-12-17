"""Create a standalone HTML spatial comparison from separately labelled datasets."""
import argparse,json,html,math
from pathlib import Path
from collections import defaultdict,Counter

def read(path):
    maps=defaultdict(Counter); stats=defaultdict(Counter)
    for name in ('train','validation','test'):
        with (Path(path)/(name+'.jsonl')).open() as f:
            for line in f:
                r=json.loads(line); o=r['features']; m=r['map']; maps[m][(o['x']//128,o['y']//128)]+=r['dt_ms']; s=stats[m]; s['samples']+=1; s['ms']+=r['dt_ms']; s['stationary_ms']+=r['dt_ms'] if math.hypot(o['vx'],o['vy'])<32 else 0
    return maps,stats

def render(human,output,before=None,after=None):
    sets={label:read(path) for label,path in [('Human',human),('Before',before),('After',after)] if path}
    parts=['<!doctype html><meta charset="utf-8"><title>Bot Warfare spatial analytics</title><style>body{font:16px system-ui;background:#111827;color:#e5e7eb;margin:32px}section{display:flex;gap:20px;flex-wrap:wrap}article{background:#1f2937;padding:16px;border-radius:8px}svg{width:300px;height:300px}h2{margin-top:40px}</style><h1>Bot Warfare spatial analytics</h1><p>128-unit XY occupancy bins, weighted by observed interval. Shared map bounds and occupancy fraction scale. Floors overlap; no map geometry. Labels are supplied by the operator.</p>']
    for m in sorted(set().union(*(set(v[0]) for v in sets.values()))):
        cells=[c for maps,_ in sets.values() for c in maps.get(m,{})]; lo=min(x for x,y in cells); hi=max(x for x,y in cells); bottom=min(y for x,y in cells); top=max(y for x,y in cells); w=hi-lo+1; h=top-bottom+1
        peak=max((v/sum(maps[m].values()) for maps,_ in sets.values() if maps.get(m) for v in maps[m].values()),default=1)
        parts.append(f'<h2>{html.escape(m)}</h2><section>')
        for label in ('Human','Before','After'):
            parts.append(f'<article><h3>{label}</h3>'); maps,stats=sets.get(label,({},{})); c=maps.get(m,{})
            if not c: parts.append('<p>No recorded data</p></article>'); continue
            total=sum(c.values()); s=stats[m]; parts.append(f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" style="background:#0b1220">')
            for (x,y),v in c.items():
                opacity=0.1+0.9*(v/total/peak)**.5; parts.append(f'<rect x="{x-lo}" y="{top-y}" width="1" height="1" fill="#f59e0b" opacity="{opacity:.3f}"/>')
            parts.append(f'</svg><p>{s["samples"]:,} transitions · {s["ms"]/1000:.1f} observed seconds<br>Stationary: {100*s["stationary_ms"]/s["ms"]:.1f}%</p></article>')
        parts.append('</section>')
    Path(output).write_text(''.join(parts),encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('human'); p.add_argument('output'); p.add_argument('--before'); p.add_argument('--after'); a=p.parse_args(); render(a.human,a.output,a.before,a.after)
