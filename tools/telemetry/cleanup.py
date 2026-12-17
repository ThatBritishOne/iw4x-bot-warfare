"""Expire completed telemetry archives in a dedicated directory. Never touches active logs."""
import argparse
import time
from pathlib import Path


def cleanup(root, days, limit, apply=False):
    files = sorted((p for p in root.glob('*.csv.gz') if p.is_file() and not p.is_symlink()), key=lambda p: p.stat().st_mtime)
    total = sum(p.stat().st_size for p in files)
    cutoff = time.time() - days * 86400
    for p in files:
        stat = p.stat()
        if stat.st_mtime >= cutoff and total <= limit:
            continue
        print(('Deleting' if apply else 'Would delete'), p, stat.st_size)
        if apply:
            p.unlink()
        total -= stat.st_size
    print(f'Projected retained archive bytes: {total}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--days', type=int, default=30)
    parser.add_argument('--max-mib', type=int, default=1024)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    if not args.directory.is_dir() or args.days < 1 or args.max_mib < 1:
        parser.error('Existing archive directory and positive limits required')
    cleanup(args.directory, args.days, args.max_mib * 1024**2, args.apply)
