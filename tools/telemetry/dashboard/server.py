"""Bot Warfare local live dashboard (Python 3.9+, standard library only)."""
import argparse
import json
import math
import mimetypes
import os
import shutil
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from store import COHORTS, CELL, LABEL, CohortIndex, compare

STATIC = Path(__file__).with_name('static')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    from policy_report import report as policy_report
except ImportError:
    policy_report = None


def read_json(path, max_bytes=2*1024*1024):
    with path.open('rb') as f:
        data = f.read(max_bytes+1)
    if len(data) > max_bytes:
        raise ValueError('JSON size limit exceeded')
    return json.loads(data)


def asset(root, name):
    if root is None or not LABEL.fullmatch(name):
        return None
    root = root.resolve()
    try:
        config = root / (name + '.json')
        if config.resolve().parent != root:
            return None
        obj = read_json(config, 16384)
        image = (root / obj['image']).resolve()
        w, h = int(obj['width']), int(obj['height'])
        matrix = list(map(float, obj['world_to_pixel']))
        if (image.parent != root or image.suffix.lower() not in ('.png', '.jpg', '.jpeg')
                or not image.is_file() or image.stat().st_size > 8*1024*1024
                or not (0 < w <= 8192 and 0 < h <= 8192) or len(matrix) != 6
                or not all(math.isfinite(v) for v in matrix)
                or abs(matrix[0]*matrix[4]-matrix[1]*matrix[3]) < 1e-12):
            return None
        return dict(width=w, height=h, matrix=matrix, validated=obj.get('validated') is True), image
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        return None


def optional_data(args):
    result = dict(policy=None, model=None, candidate=None, resources={}, warnings=[])
    if args.log:
        if policy_report is None:
            result['warnings'].append('Policy diagnostics parser not installed; install Phase 11H.')
        else:
            try:
                with args.log.open('rb') as f:
                    size = f.seek(0, 2)
                    f.seek(max(0, size - 4*1024*1024))
                    if size > 4*1024*1024:
                        f.readline()
                    result['policy'] = policy_report(f.read(4*1024*1024).decode('utf-8', 'replace').splitlines())
            except (OSError, ValueError):
                result['warnings'].append('Policy log unavailable.')
    if args.model_dir:
        try:
            metrics = read_json(args.model_dir / 'metrics.json')
            history = [float(v) for v in metrics['validation_history'][:1000]]
            if not history or not all(math.isfinite(v) and v >= 0 for v in history):
                raise ValueError('bad history')
            model = dict(history=history, label=args.model_dir.name)
            for name in ('validation', 'test'):
                value = float(metrics[name]['loss'])
                if math.isfinite(value):
                    model[name+'_loss'] = value
            result['model'] = model
        except (OSError, ValueError, KeyError, TypeError):
            result['warnings'].append('Model metrics unavailable.')
    # Only expose aggregate offline metrics, never checkpoints, group IDs or raw rows.
    if getattr(args, 'candidate_dir', None):
        try:
            c = read_json(args.candidate_dir / 'comparison.json', 8*1024*1024)
            reference, candidate = float(c['reference_loss']), float(c['candidate_loss'])
            groups, wins = int(c['groups']), int(c['wins'])
            if not all(math.isfinite(v) and v >= 0 for v in (reference,candidate)) or not 0 <= wins <= groups or groups < 3:
                raise ValueError('Invalid candidate metrics')
            result['candidate'] = dict(label=args.candidate_dir.name,
                reference_loss=reference, candidate_loss=candidate, groups=groups,
                wins=wins, recommended_for_live_trial=candidate < reference and wins > groups/2)
        except (OSError, ValueError, KeyError, TypeError):
            result['warnings'].append('Candidate comparison unavailable.')
    try:
        usage = shutil.disk_usage(args.human if args.human.exists() else Path.cwd())
        result['resources']['disk_free'] = usage.free
        result['resources']['disk_total'] = usage.total
    except OSError:
        pass
    if hasattr(os, 'getloadavg'):
        result['resources']['host_load_1m'] = round(os.getloadavg()[0], 2)
    try:
        info = dict(line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())
        result['resources']['host_memory_total'] = int(info['MemTotal'].split()[0])*1024
        result['resources']['host_memory_available'] = int(info['MemAvailable'].split()[0])*1024
    except (OSError, KeyError, ValueError):
        pass
    return result


class Dashboard:
    def __init__(self, args):
        self.args = args
        self.indexes = {c: CohortIndex(p, c, args.max_archives) for c,p in
                        zip(COHORTS, (args.human,args.before,args.after))}
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.overview = dict(ready=False, maps=[], cohorts={}, updated=None, interval=args.interval)
        self.maps = {}

    def refresh(self):
        for index in self.indexes.values():
            try:
                index.scan()
            except (OSError, ValueError, OverflowError):
                # A partially indexed archive must never be double counted.
                index.reset()
                raise
        keys = sorted(set().union(*(i.buckets.keys() for i in self.indexes.values())))
        maps = {}
        overview_maps = []
        for key in keys:
            buckets = {c:i.buckets.get(key) for c,i in self.indexes.items()}
            values = {c:b.summary(True) if b else None for c,b in buckets.items()}
            scores = {c:compare(buckets['human'], buckets[c]) for c in ('baseline','learned')}
            maps[key] = dict(map=key[0], mode=key[1], cohorts=values, scores=scores, cell=CELL)
            overview_maps.append(dict(map=key[0], mode=key[1],
                samples={c:v['samples'] if v else 0 for c,v in values.items()},
                matches={c:v['matches'] if v else 0 for c,v in values.items()}))
        data = dict(ready=True, maps=overview_maps, cohorts={c:i.status() for c,i in self.indexes.items()},
                    updated=time.time(), interval=self.args.interval, **optional_data(self.args))
        with self.lock:
            self.maps, self.overview = maps, data

    def loop(self):
        while not self.stop.is_set():
            try:
                self.refresh()
            except Exception as exc:
                # Preserve last complete snapshot and retry at the next interval.
                with self.lock:
                    self.overview = dict(self.overview, error=f'Refresh failed ({type(exc).__name__}); retaining last complete snapshot.')
                print(f'Dashboard refresh failed: {type(exc).__name__}: {exc}', file=sys.stderr)
            self.stop.wait(self.args.interval)


def handler_for(dashboard):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            port = self.server.server_address[1]
            allowed = {f'127.0.0.1:{port}', f'localhost:{port}'}
            if self.headers.get('Host') not in allowed:
                self.send_error(403)
                return
            origin = self.headers.get('Origin')
            if origin and origin not in {f'http://{host}' for host in allowed}:
                self.send_error(403)
                return
            url = urlsplit(self.path)
            if url.path == '/api/overview':
                with dashboard.lock:
                    data = dashboard.overview
                return self.json(data)
            if url.path == '/api/map':
                q = parse_qs(url.query)
                key = (q.get('map',[''])[0], q.get('mode',[''])[0])
                with dashboard.lock:
                    data = dashboard.maps.get(key)
                if data is None:
                    return self.send_error(404)
                a = asset(dashboard.args.minimaps, key[0])
                return self.json(dict(data, asset=a[0] if a else None))
            if url.path == '/api/minimap':
                name = parse_qs(url.query).get('map',[''])[0]
                with dashboard.lock:
                    known = any(key[0] == name for key in dashboard.maps)
                a = asset(dashboard.args.minimaps,name) if known else None
                if not a:
                    return self.send_error(404)
                return self.file(a[1])
            static = {'/':'index.html','/app.js':'app.js','/style.css':'style.css'}
            if url.path in static:
                return self.file(STATIC/static[url.path])
            self.send_error(404)

        def json(self, data):
            body = json.dumps(data, separators=(',',':'), allow_nan=False).encode()
            self.respond(body,'application/json; charset=utf-8')

        def file(self, path):
            try:
                body = path.read_bytes()
            except OSError:
                return self.send_error(404)
            self.respond(body,mimetypes.guess_type(str(path))[0] or 'application/octet-stream')

        def respond(self, body, content_type):
            self.send_response(200)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass  # no access-log spam for background polling
    return Handler


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--human',required=True,type=Path)
    p.add_argument('--before',required=True,type=Path)
    p.add_argument('--after',required=True,type=Path)
    p.add_argument('--minimaps',type=Path)
    p.add_argument('--log',type=Path)
    p.add_argument('--model-dir',type=Path)
    p.add_argument('--candidate-dir',type=Path,help='Optional offline candidate comparison; does not change the active model')
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--interval',type=int,default=60)
    p.add_argument('--max-archives',type=int,default=2000)
    args = p.parse_args()
    if not 15 <= args.interval <= 3600 or not 1 <= args.max_archives <= 20000 or not 1024 <= args.port <= 65535:
        p.error('interval 15–3600, max-archives 1–20000, port 1024–65535')
    dashboard = Dashboard(args)
    with ThreadingHTTPServer(('127.0.0.1',args.port),handler_for(dashboard)) as server:
        worker = threading.Thread(target=dashboard.loop,daemon=True)
        worker.start()
        print(f'Bot Warfare Dashboard: http://127.0.0.1:{args.port}',flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            dashboard.stop.set()


if __name__ == '__main__':
    main()
