"""Generate provisional radar transforms from original map entities."""
import argparse
import json
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw


def entities(text):
    for block in re.findall(r'\{([^{}]*)\}', text):
        yield dict(re.findall(r'"([^"\n]*)"\s+"([^"\n]*)"', block))


def calibration(text, width, height, aspect=1.0, default_yaw=0.0):
    ents = list(entities(text))
    world = [e for e in ents if e.get('classname') == 'worldspawn']
    corners = [tuple(map(float, e['origin'].split())) for e in ents if e.get('targetname') == 'minimap_corner']
    if len(world) != 1 or len(corners) != 2 or any(len(p) != 3 for p in corners):
        raise ValueError('Expected one worldspawn and two minimap corners')
    yaw = float(world[0].get('northyaw', default_yaw))
    if not all(math.isfinite(v) for v in [yaw, aspect, *corners[0], *corners[1]]) or aspect < 0:
        raise ValueError('Invalid compass metadata')
    n = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
    w = (-n[1], n[0])
    def dot(p, v):
        return p[0]*v[0] + p[1]*v[1]
    ns = sorted(dot(p, n) for p in corners)
    ws = sorted(dot(p, w) for p in corners)
    dy, dx = ns[1]-ns[0], ws[1]-ws[0]
    if min(dx, dy) < 1e-6:
        raise ValueError('Degenerate compass bounds')
    if aspect > 0:
        dx, dy = max(dx, dy*aspect), max(dy, dx/aspect)
    north, west = sum(ns)/2+dy/2, sum(ws)/2+dx/2
    return {'width': width, 'height': height, 'north_yaw': yaw,
            'north_yaw_defaulted': 'northyaw' not in world[0], 'aspect_ratio': aspect,
            'northwest': [north*n[i]+west*w[i] for i in range(2)],
            'southeast': [(north-dy)*n[i]+(west-dx)*w[i] for i in range(2)],
            'world_to_pixel': [-w[0]*width/dx, -w[1]*width/dx, west*width/dx,
                               -n[0]*height/dy, -n[1]*height/dy, north*height/dy],
            'validated': False}


def preview(image, config, waypoint, output):
    a,b,c,d,e,f = config['world_to_pixel']
    draw = ImageDraw.Draw(image)
    inside = total = 0
    for line in waypoint.read_text().splitlines()[1:]:
        if not line.strip():
            continue
        x,y,z = map(float, line.split(',')[0].split())
        u,v = a*x+b*y+c, d*x+e*y+f
        total += 1
        if 0 <= u < image.width and 0 <= v < image.height:
            inside += 1
            draw.ellipse((u-2,v-2,u+2,v+2), fill='#00ffff')
    image.save(output)
    return inside, total


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--entities', required=True, type=Path)
    p.add_argument('--minimaps', type=Path, default=Path('minimaps'))
    p.add_argument('--waypoints', type=Path, default=Path('scriptdata/waypoints'))
    p.add_argument('--aspect', type=float, default=1.0)
    p.add_argument('--default-yaw', type=float, default=0.0)
    p.add_argument('--overwrite', action='store_true')
    args = p.parse_args()
    if not args.entities.is_dir() or not args.minimaps.is_dir():
        p.error('Entity and minimap directories must exist')
    previews = args.minimaps / 'previews'
    previews.mkdir(exist_ok=True)
    count = missing = failed = skipped = 0
    for path in sorted(args.minimaps.glob('mp_*.png')):
        target = path.with_suffix('.json')
        source = args.entities / (path.stem + '.d3dbsp.ents')
        if target.exists() and not args.overwrite:
            skipped += 1
            continue
        if not source.is_file():
            print(f'{path.stem}: missing entities'); missing += 1; continue
        try:
            with Image.open(path) as im:
                image = im.convert('RGBA')
            config = calibration(source.read_text(encoding='utf-8-sig', errors='replace'), *image.size, args.aspect, args.default_yaw)
            config['image'] = path.name
            config['source'] = source.name
            wp = args.waypoints / (path.stem + '_wp.csv')
            if wp.exists():
                inside, total = preview(image, config, wp, previews / path.name)
                print(f'{path.stem}: {inside}/{total} waypoints inside image; inspect preview')
            else:
                print(f'{path.stem}: no waypoint preview')
            target.write_text(json.dumps(config, indent=2)+'\n', encoding='utf-8')
            count += 1
        except (ValueError, KeyError, OSError) as exc:
            print(f'{path.stem}: {exc}'); failed += 1
    print(f'Generated {count}; missing {missing}; failed {failed}; skipped {skipped}')
    return int(failed > 0 or count+skipped == 0)


if __name__ == '__main__':
    raise SystemExit(main())
