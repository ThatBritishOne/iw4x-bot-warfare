"""Portable incremental telemetry archive collector (Python 3.9+)."""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

from cleanup import cleanup
from export import export
from context import export_context


def atomic_json(path, data):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data), encoding='utf-8')
    os.replace(temp, path)


def collect(args):
    contextual = getattr(args, 'context', False)
    root = args.directory.resolve()
    root.mkdir(parents=True, exist_ok=True)
    archives = root / 'archives'
    archives.mkdir(exist_ok=True)
    lock = root / '.collector.lock'
    try:
        lock.mkdir()
    except FileExistsError:
        raise SystemExit('Collector already running, or stale lock exists. Verify no collector is running before removing the lock directory.')
    try:
        state_path = root / 'state.json'
        state = json.loads(state_path.read_text()) if state_path.exists() else {}
        if state and (state.get('baseline', False) != args.baseline or state.get('learned', False) != getattr(args, 'learned', False) or state.get('contextual', False) != contextual):
            raise SystemExit('Use a separate output directory for each telemetry cohort.')
        source = args.log.resolve()
        if state and state['source'] != str(source):
            raise SystemExit('Use a separate output directory for each log source.')
        cleanup(archives, args.days, args.max_mib * 1024**2, True)
        if shutil.disk_usage(root).free < args.min_free_mib * 1024**2:
            print('Collection paused: insufficient free disk space.', file=sys.stderr)
            return
        with source.open('rb') as stream:
            stat = os.fstat(stream.fileno())
            identity = [stat.st_dev, stat.st_ino]
            offset = state.get('offset', 0)
            anchor = state.get('anchor', '')
            stream.seek(max(0, offset - 256))
            actual = hashlib.sha256(stream.read(min(offset, 256))).hexdigest()
            if state.get('identity') != identity or stat.st_size < offset or (offset and anchor != actual):
                offset = 0
                state = {}
            stream.seek(offset)
            data = stream.read(args.batch_mib * 1024**2)
            end = data.rfind(b'\n') + 1
            if not end:
                if len(data) == args.batch_mib * 1024**2:
                    raise SystemExit('Log line exceeds batch limit; increase --batch-mib or inspect log.')
                return
            data = data[:end]
            new_offset = offset + end
            stream.seek(max(0, new_offset - 256))
            new_anchor = hashlib.sha256(stream.read(min(new_offset, 256))).hexdigest()
        # Carry forward the last map marker across batches.
        context = state.get('context', '')
        segment = state.get('segment', 0)
        lines = data.decode('utf-8', errors='replace').splitlines()
        output = io.StringIO()
        if contextual:
            accepted, rejected = export_context(lines, output, initial_context=context, initial_segment=segment)
        else:
            accepted, rejected = export(lines, output, initial_context=context, initial_segment=segment, baseline=args.baseline, learned=getattr(args, 'learned', False))
        for line in lines:
            payload = line.partition('BWLEARNED|' if getattr(args, 'learned', False) else 'BWBASELINE|' if args.baseline else 'BWTELEMETRY|')[2].strip().split('|')
            if len(payload) == 4 and payload[0] in ('1', '2', '3') and payload[1] == 'start' and all(payload[2:]):
                context = '|'.join(payload)
                segment += 1
        generation = state.get('generation', time.time_ns())
        if not state:
            atomic_json(state_path, dict(source=str(source), identity=identity, offset=0, anchor='', context='', segment=0, generation=generation, baseline=args.baseline, learned=getattr(args, 'learned', False), contextual=contextual))
        # Stable name for retries after archive publication but before checkpoint.
        digest = hashlib.sha256(data).hexdigest()[:20]
        name = f'{generation}-{offset}-{digest}.csv.gz'
        if accepted:
            target = archives / name
            if not target.exists():
                with tempfile.NamedTemporaryFile(dir=archives, suffix='.tmp', delete=False) as temp:
                    temp_path = Path(temp.name)
                try:
                    with gzip.open(temp_path, 'wt', encoding='utf-8', newline='') as zipped:
                        zipped.write(output.getvalue())
                    if temp_path.stat().st_size > args.max_mib * 1024**2:
                        raise SystemExit('Batch exceeds archive budget; reduce --batch-mib.')
                    os.replace(temp_path, target)
                finally:
                    temp_path.unlink(missing_ok=True)
        atomic_json(state_path, dict(source=str(source), identity=identity, offset=new_offset, anchor=new_anchor, context=context, segment=segment, generation=generation, baseline=args.baseline, learned=getattr(args, 'learned', False), contextual=contextual))
        cleanup(archives, args.days, args.max_mib * 1024**2, True)
        print(f'Accepted {accepted}; rejected {rejected}; offset {new_offset}.')
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--days', type=int, default=30)
    parser.add_argument('--max-mib', type=int, default=1024)
    parser.add_argument('--min-free-mib', type=int, default=512)
    parser.add_argument('--batch-mib', type=int, default=4)
    cohorts = parser.add_mutually_exclusive_group()
    cohorts.add_argument('--baseline', action='store_true')
    cohorts.add_argument('--learned', action='store_true')
    cohorts.add_argument('--context', action='store_true', help='Collect Phase 12 human context into a separate directory.')
    args = parser.parse_args()
    if min(args.days, args.max_mib, args.min_free_mib, args.batch_mib) < 1:
        parser.error('Limits must be positive.')
    collect(args)


if __name__ == '__main__':
    main()
