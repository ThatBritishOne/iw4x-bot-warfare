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

from store import CELL, LABEL, CohortIndex, compare
from diagnostics import tail, summarise

STATIC = Path(__file__).with_name('static')
MAX_LEARNED = 4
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


def named_path(value):
    label, sep, path = value.partition('=')
    if not sep or not LABEL.fullmatch(label) or not path:
        raise argparse.ArgumentTypeError('Expected NAME=PATH (letters, numbers, hyphens and underscores)')
    return label, Path(path)


def cohort_settings(args):
    cohorts = [('human', 'Human', args.human, 'human'),
               ('baseline', 'Baseline', args.before, 'baseline'),
               ('learned', getattr(args, 'after_label', 'After'), args.after, 'learned')]
    extra = getattr(args, 'learned_cohort', []) or []
    if len(extra) >= MAX_LEARNED:
        raise ValueError(f'At most {MAX_LEARNED} learned cohorts including --after are supported')
    for name, root in extra:
        cohorts.append((name, name, root, 'learned'))
    ids, labels, paths = set(), set(), set()
    for key, label, path, kind in cohorts:
        if not LABEL.fullmatch(key) or not LABEL.fullmatch(label) or key.casefold() in ids or label.casefold() in labels:
            raise ValueError('Cohort IDs and labels must be unique')
        # Duplicate directory aliases accidentally count the same source twice.
        root = path.resolve()
        canonical = root if root.name == 'archives' or any(root.glob('*.csv.gz')) else (root/'archives').resolve()
        if canonical in paths or root in paths:
            raise ValueError('Each cohort must use an independent archive directory')
        ids.add(key.casefold())
        labels.add(label.casefold())
        paths.add(canonical)
    return cohorts


def model_history(directory):
    metrics = read_json(directory/'metrics.json')
    history = [float(v) for v in metrics['validation_history'][:1000]]
    if not history or not all(math.isfinite(v) and v >= 0 for v in history):
        raise ValueError('bad history')
    model = dict(history=history, label=directory.name,
                 selection='Equal-group validation loss' if metrics.get('validation_selection') == 'equal_group_loss'
                 else 'Validation loss')
    for name in ('validation', 'test'):
        value = float(metrics[name]['loss'])
        if math.isfinite(value) and value >= 0:
            model[name+'_loss'] = value
    return model


def optional_data(args, diagnostic_cache=None):
    result = dict(policy=None, live_policy=None, performance={}, behaviour_events={}, model=None, model_histories=[], candidate=None, resources={}, warnings=[])
    sources = [('Live', args.log)] if args.log else []
    sources.extend(getattr(args, 'performance_log', []) or [])
    for name, source in sources:
        try:
            st = source.stat()
            identity = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
            cached = diagnostic_cache.get(name) if diagnostic_cache is not None else None
            if cached is not None and cached[0] == identity:
                summary = cached[1]
            else:
                summary = summarise(tail(source), policy_report)
                if diagnostic_cache is not None:
                    diagnostic_cache[name] = (identity, summary)
            entry = dict(summary['performance'], policy_ids=summary['policy_ids'],
                         modified=st.st_mtime)
            result['performance'][name] = entry
            if name == 'Live':
                result['policy'] = summary['policy']
                result['live_policy'] = summary['latest_policy']
                result['behaviour_events'] = summary['events']
        except (OSError, ValueError, OverflowError):
            result['warnings'].append(f'{name} diagnostic log unavailable.')
    if args.log and policy_report is None:
        result['warnings'].append('Policy diagnostics parser not installed; install Phase 11H.')
    if args.model_dir:
        try:
            result['model'] = model_history(args.model_dir)
            result['model_histories'].append(result['model'])
        except (OSError, ValueError, KeyError, TypeError, OverflowError):
            result['warnings'].append('Model metrics unavailable.')
    candidate_dir = getattr(args, 'candidate_dir', None)
    if candidate_dir and (candidate_dir/'metrics.json').is_file() and candidate_dir != args.model_dir:
        try:
            result['model_histories'].append(model_history(candidate_dir))
        except (OSError, ValueError, KeyError, TypeError, OverflowError):
            result['warnings'].append('Candidate training history unavailable.')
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
            for key in ('reference_sha256', 'candidate_sha256'):
                v = c.get(key)
                if isinstance(v, str) and len(v) == 64 and all(ch in '0123456789abcdef' for ch in v):
                    result['candidate'][key] = v[:8]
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
        settings = cohort_settings(args)
        self.labels = {key:label for key,label,_,_ in settings}
        self.learned = [key for key,_,_,kind in settings if kind == 'learned']
        self.indexes = {key:CohortIndex(root, kind, args.max_archives) for key,_,root,kind in settings}
        self.schema = dict(cohort_labels=self.labels, learned_cohorts=self.learned)
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.overview = dict(ready=False, maps=[], cohorts={}, updated=None, interval=args.interval, **self.schema)
        self.maps = {}
        self.diagnostic_cache = {}

    def refresh(self):
        for index in self.indexes.values():
            try:
                index.scan()
            except (OSError, ValueError, OverflowError):
                # A partially indexed archive must never be double counted.
                index.reset()
                raise
        seen = set()
        for key in self.learned:
            names = {entry[2].name for entry in self.indexes[key].files}
            if seen.intersection(names):
                raise ValueError('Duplicate archive identities between learned cohorts; check archive sources')
            seen.update(names)
        keys = sorted(set().union(*(i.buckets.keys() for i in self.indexes.values())))
        maps = {}
        overview_maps = []
        for key in keys:
            buckets = {c:i.buckets.get(key) for c,i in self.indexes.items()}
            values = {c:b.summary(True) if b else None for c,b in buckets.items()}
            scores = {c:compare(buckets['human'], buckets[c]) for c in ('baseline',*self.learned)}
            maps[key] = dict(map=key[0], mode=key[1], cohorts=values, scores=scores, cell=CELL)
            overview_maps.append(dict(map=key[0], mode=key[1],
                samples={c:v['samples'] if v else 0 for c,v in values.items()},
                matches={c:v['matches'] if v else 0 for c,v in values.items()}, scores=scores))
        data = dict(ready=True, maps=overview_maps, cohorts={c:i.status() for c,i in self.indexes.items()},
                    updated=time.time(), interval=self.args.interval, **self.schema, **optional_data(self.args, self.diagnostic_cache))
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
    p.add_argument('--after',required=True,type=Path,help='First learned telemetry cohort (legacy compatible)')
    p.add_argument('--after-label',default='After',help='Label for --after, e.g. V2')
    p.add_argument('--learned-cohort',action='append',type=named_path,default=[],metavar='NAME=PATH',
                   help='Additional independent learned archive source (repeatable, at most three)')
    p.add_argument('--performance-log',action='append',type=named_path,default=[],metavar='NAME=PATH',
                   help='Optional archived diagnostic log for comparison (repeatable, at most three)')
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
    names = [name.casefold() for name,_ in args.performance_log]
    if len(names) > 3 or len(set(names)) != len(names) or 'live' in names:
        p.error('At most three uniquely named archived diagnostic logs; Live is reserved')
    log_paths = [path.resolve() for _,path in args.performance_log]
    if args.log:
        log_paths.append(args.log.resolve())
    if len(log_paths) != len(set(log_paths)):
        p.error('Each performance log must be a distinct source')
    try:
        dashboard = Dashboard(args)
    except ValueError as exc:
        p.error(str(exc))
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
