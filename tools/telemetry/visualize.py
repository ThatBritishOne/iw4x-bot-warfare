"""Standalone spatial report with optional calibrated minimap images."""
import argparse
import base64
import html
import json
import math
from collections import Counter, defaultdict
from pathlib import Path


def read(path):
    maps, stats = defaultdict(Counter), defaultdict(Counter)
    for name in ('train', 'validation', 'test'):
        with (Path(path) / (name + '.jsonl')).open() as source:
            for line in source:
                r = json.loads(line)
                o, m, dt = r['features'], r['map'], r['dt_ms']
                maps[m][(o['x'] // 128, o['y'] // 128)] += dt
                s = stats[m]
                s['samples'] += 1
                s['ms'] += dt
                s['stationary_ms'] += dt if math.hypot(o['vx'], o['vy']) < 32 else 0
    return maps, stats


def asset(root, m):
    if not root:
        return None
    root = Path(root)
    config = root / (m + '.json')
    if not config.exists():
        image = root / (m + '.png')
        if not image.is_file():
            return None
        import struct
        data = image.read_bytes()
        w,h = struct.unpack_from('>II', data, 16)
        return w,h,None,'data:image/png;base64,'+base64.b64encode(data).decode('ascii'),False
    c = json.loads(config.read_text())
    image = root / c['image']
    mime = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg'}[image.suffix.lower()]
    if image.resolve().parent != root.resolve():
        raise ValueError('Image must be inside minimap directory')
    a, b, d, e, f, g = map(float, c['world_to_pixel'])
    w, h = int(c['width']), int(c['height'])
    if w <= 0 or h <= 0 or not all(map(math.isfinite, (a,b,d,e,f,g))) or abs(a*f-b*e) < 1e-12:
        raise ValueError('Invalid minimap calibration: ' + m)
    uri = 'data:' + mime + ';base64,' + base64.b64encode(image.read_bytes()).decode('ascii')
    return w, h, (a,b,d,e,f,g), uri, c.get("validated", False)


def render(human, output, before=None, after=None, minimaps=None):
    sets = {label: read(path) for label, path in [('Human', human), ('Before', before), ('After', after)] if path}
    names = sorted(set().union(*(set(v[0]) for v in sets.values())))
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Bot Warfare / Analytics</title><style>
*{box-sizing:border-box}body{margin:0;background:#101214;color:#d9dcdf;font:14px Arial,sans-serif}header{border-bottom:1px solid #34383c;padding:20px 28px;display:flex;justify-content:space-between;align-items:center}h1{font-size:19px;margin:0}main{max-width:1600px;margin:auto;padding:24px 28px}select,button{background:#202428;color:inherit;border:1px solid #41464b;padding:9px;font:inherit}label{color:#aeb5bc}h2{font-size:21px;margin:24px 0 8px}h3{font-size:14px;margin:0 0 12px}p{line-height:1.5;color:#aeb5bc}section{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}article{border:1px solid #34383c;background:#181b1e;padding:14px;min-width:0}svg{display:block;width:100%;height:340px;background:#0d0f11}table{width:100%;border-collapse:collapse;margin-top:16px}th,td{text-align:left;padding:10px;border-bottom:1px solid #34383c}th{color:#aeb5bc;font-weight:normal}small{color:#aeb5bc}.toolbar{display:flex;gap:16px;align-items:center;flex-wrap:wrap}.legend{display:inline-block;width:100px;height:8px;background:linear-gradient(90deg,#f59e0b22,#f59e0b)}[hidden]{display:none!important}@media(max-width:850px){section{grid-template-columns:1fr}svg{height:300px}}
</style><header><h1>BOT WARFARE / Analytics</h1><small>Offline spatial report</small></header><main><div class="toolbar"><label>Map <select id="map">''']
    for i,m in enumerate(names):
        parts.append(f'<option value="{i}">{html.escape(m)}</option>')
    parts.append('''</select></label><label><input id="heat" type="checkbox" checked> Occupancy overlay</label><label>Opacity <input id="opacity" type="range" min="0" max="100" value="85"></label><span class="legend"></span><small>Low → high relative occupancy</small></div><p>Shared bounds and scale per map. Time-weighted 128-unit cells. Floors overlap. Dataset labels are operator supplied.</p>''')
    for i,m in enumerate(names):
        cells = [c for maps,_ in sets.values() for c in maps.get(m,{})]
        lo, hi = min(x for x,y in cells), max(x for x,y in cells)
        bottom, top = min(y for x,y in cells), max(y for x,y in cells)
        background = asset(minimaps,m)
        if background:
            w,h,coefficients,uri,validated = background
            a,b,d,e,f,g = coefficients or (0,0,0,0,0,0)
            transform = f'matrix({a*128} {e*128} {b*128} {f*128} {d} {g})'
            bg = f'<image href="{uri}" width="{w}" height="{h}"/>'
        else:
            w,h = hi-lo+1,top-bottom+1
            transform = f'matrix(1 0 0 -1 {-lo} {top+1})'
            bg = ''
        peak = max(v/sum(maps[m].values()) for maps,_ in sets.values() if maps.get(m) for v in maps[m].values())
        parts.append(f'<div class="map-panel" data-map="{i}" {"hidden" if i else ""}><h2>{html.escape(m)}</h2><p>{("Calibrated minimap" if background[4] else "Provisional calibration — verify waypoint alignment" if background[2] else "Calibration required — occupancy hidden") if background else "World-coordinate grid — no calibrated minimap installed"}</p><section>')
        rows=[]
        for label in ('Human','Before','After'):
            maps,stats = sets.get(label,({},{})); c=maps.get(m,{})
            parts.append(f'<article><h3>{label}</h3>')
            if not c:
                parts.append((f'<svg viewBox="0 0 {w} {h}">{bg}</svg>' if bg else '')+'<p>No recorded data</p></article>'); rows.append((label,'—','—','—')); continue
            total=sum(c.values()); s=stats[m]
            parts.append(f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">{bg}<g class="heat" opacity=".85" transform="{transform}">')
            for (x,y),v in (c.items() if not background or background[2] else []):
                opacity=(v/total/peak)**.5
                parts.append(f'<rect x="{x}" y="{y}" width="1" height="1" fill="#f59e0b" opacity="{opacity:.3f}"><title>{v/1000:.2f} observed seconds</title></rect>')
            parts.append('</g></svg></article>')
            rows.append((label,f'{s["samples"]:,}',f'{s["ms"]/1000:.1f}',f'{100*s["stationary_ms"]/s["ms"]:.1f}%'))
        parts.append('</section><table><thead><tr><th>Cohort</th><th>Transitions</th><th>Observed seconds</th><th>Stationary time</th></tr></thead><tbody>')
        for row in rows:
            parts.append('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>')
        parts.append('</tbody></table></div>')
    parts.append('''</main><script>const map=document.getElementById('map'),heat=document.getElementById('heat'),opacity=document.getElementById('opacity');function update(){document.querySelectorAll('.map-panel').forEach(p=>p.hidden=p.dataset.map!==map.value);document.querySelectorAll('.heat').forEach(p=>{p.style.display=heat.checked?'':'none';p.style.opacity=opacity.value/100})}map.onchange=heat.onchange=opacity.oninput=update;update()</script></html>''')
    Path(output).write_text(''.join(parts),encoding='utf-8')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('human'); p.add_argument('output'); p.add_argument('--before'); p.add_argument('--after'); p.add_argument('--minimaps')
    a=p.parse_args(); render(a.human,a.output,a.before,a.after,a.minimaps)
