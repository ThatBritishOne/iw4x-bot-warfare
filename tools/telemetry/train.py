"""Train bounded statistical behaviour profiles from a Phase 5D report."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import tempfile
import uuid
from datetime import datetime, timezone

from analyze import waypoints


def train(report, graph_dir, min_samples=500, min_transitions=20):
    if report.get('schema') != 1:
        raise ValueError('Unsupported analysis schema')
    profiles = []
    for row in report['maps']:
        name, mode = row['map'], row['gametype']
        if not all(re.fullmatch(r'[A-Za-z0-9_]+', s) for s in (name, mode)):
            raise ValueError('Invalid map or mode')
        n = row['samples']
        if type(n) is not int or n < min_samples:
            continue
        profile = {'map': name, 'gametype': mode, 'samples': n}
        for field in ('stance', 'weapons'):
            counts = row[field]
            if any(type(v) is not int or v < 0 for v in counts.values()) or sum(counts.values()) != n:
                raise ValueError('Invalid histogram')
            profile[field] = {k: round(v / n, 6) for k, v in sorted(counts.items())}
        firing, speed = row['firing'], row['mean_speed']
        if not 0 <= firing <= n or not math.isfinite(speed) or speed < 0:
            raise ValueError('Invalid behaviour statistics')
        profile.update(firing_rate=round(firing / n, 6), mean_speed=speed, routes={})
        profile['combat'] = {}
        for weapon, group in sorted(row.get('combat', {}).items()):
            count = group['samples']
            if not re.fullmatch(r'[A-Za-z0-9_]{1,32}', weapon) or type(count) is not int or not 100 <= count <= n:
                continue
            stance = group['stance']
            if any(type(v) is not int or v < 0 for v in stance.values()) or sum(stance.values()) != count:
                raise ValueError('Invalid combat stance histogram')
            ads_n, ads_sum = group['ads_samples'], group['ads_sum']
            speed_sum = group['speed_sum']
            if not 0 <= ads_n <= count or not 0 <= ads_sum <= ads_n * 100 or not math.isfinite(speed_sum) or speed_sum < 0:
                raise ValueError('Invalid combat statistics')
            profile['combat'][weapon] = dict(samples=count, crouch_percent=round(100 * stance.get('crouch', 0) / count), prone_percent=round(100 * stance.get('prone', 0) / count), mean_speed=round(speed_sum / count, 2), mean_ads=round(ads_sum / ads_n, 2) if ads_n >= 100 else None)
        profile['engagements'] = {}
        for weapon, groups in sorted(row.get('engagements', {}).items()):
            if not re.fullmatch(r'[A-Za-z0-9_]{1,32}', weapon):
                continue
            for action, group in sorted(groups.items()):
                if action not in {s + '_' + m for s in ('stand', 'crouch', 'prone') for m in ('stationary', 'moving')}:
                    continue
                count = group['intervals']
                loss = group['health_loss_intervals']
                if type(count) is not int or type(loss) is not int or not 0 <= loss <= count <= n:
                    raise ValueError('Invalid engagement counts')
                if count >= 100:
                    profile['engagements'].setdefault(weapon, {})[action] = dict(intervals=count, observed_health_loss_rate=round(loss / count, 6))
        path = graph_dir / (name + '_wp.csv')
        if path.is_file():
            import hashlib
            graph = waypoints(path)
            profile['graph_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            counts = {}
            for edge, count in row['edges'].items():
                a, b = map(int, edge.split(':'))
                if not 0 <= a < len(graph) or b not in graph[a][1] or type(count) is not int or count < 0:
                    raise ValueError('Invalid observed edge')
                counts.setdefault(a, {})[b] = count
            for a, observed in sorted(counts.items()):
                total = sum(observed.values())
                if total < min_transitions:
                    continue
                edges = sorted(graph[a][1])
                # Laplace smoothing retains a nonzero probability for unseen routes.
                denom = total + len(edges)
                profile['routes'][str(a)] = {'observations': total, 'probabilities': {str(b): round((observed.get(b, 0) + 1) / denom, 6) for b in edges}}
        profiles.append(profile)
    return {'schema': 1, 'kind': 'statistical-behaviour', 'profiles': profiles}


def publish(model, directory, keep=5, max_mib=64):
    if not model['profiles']:
        raise ValueError('Insufficient data; existing models unchanged')
    directory.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(model, indent=2, allow_nan=False).encode('utf-8')
    limit = max_mib * 1024 * 1024
    if len(payload) > limit:
        raise ValueError('Model exceeds storage budget')
    # Exclusive lock prevents concurrent publishers. Stale locks require manual review.
    lock = directory / '.train.lock'
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.close(fd)
    temp = None
    try:
        name = 'model-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '-' + uuid.uuid4().hex[:8] + '.json'
        with tempfile.NamedTemporaryFile(dir=directory, delete=False) as stream:
            temp = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        target = directory / name
        os.replace(temp, target)
        files = sorted((p for p in directory.iterdir() if not p.is_symlink() and p.is_file() and re.fullmatch(r'model-\d{8}T\d{12}Z-[0-9a-f]{8}\.json', p.name)), reverse=True)
        total = sum(p.stat().st_size for p in files)
        while len(files) > keep or total > limit:
            old = files.pop()
            total -= old.stat().st_size
            old.unlink()
        return target
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('waypoints', type=Path)
    parser.add_argument('models', type=Path)
    parser.add_argument('--min-samples', type=int, default=500)
    parser.add_argument('--min-transitions', type=int, default=20)
    parser.add_argument('--keep', type=int, default=5)
    parser.add_argument('--max-mib', type=int, default=64)
    args = parser.parse_args()
    if min(args.min_samples, args.min_transitions, args.keep, args.max_mib) < 1:
        parser.error('Limits must be positive')
    try:
        model = train(json.loads(args.report.read_text(encoding='utf-8')), args.waypoints, args.min_samples, args.min_transitions)
        print(publish(model, args.models, args.keep, args.max_mib))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'Training failed: {exc}\n')


if __name__ == '__main__':
    main()
