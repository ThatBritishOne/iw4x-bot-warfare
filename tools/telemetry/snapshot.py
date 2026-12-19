"""Create a bounded, private snapshot of immutable cohort archives for offline training."""
import argparse
import os
import re
import shutil
import tarfile
import tempfile
from pathlib import Path

NAME = re.compile(r'\d+-\d+-[0-9a-f]{20}\.csv\.gz')


def snapshot(human, baseline, learned, output, max_mib=512, min_free_mib=1024, replace=False):
    output = Path(output)
    if output.exists() and not replace:
        raise ValueError('Output exists; use a new name or --replace for a rolling snapshot')
    if min(max_mib,min_free_mib) < 1:
        raise ValueError('Size limits must be positive')
    files = []
    counts = {}
    for cohort, root in zip(('human','baseline','learned'),map(Path,(human,baseline,learned))):
        root = root/'archives' if (root/'archives').is_dir() else root
        selected = sorted(p for p in root.glob('*.csv.gz') if NAME.fullmatch(p.name) and p.is_file())
        if not selected:
            raise ValueError(f'No {cohort} archives in {root}')
        counts[cohort] = len(selected)
        for file in selected:
            files.append((file,cohort+'/'+file.name,file.stat().st_size))
    size = sum(n for _,_,n in files)
    if size + 2048*len(files) > max_mib*1024**2:
        raise ValueError('Snapshot exceeds configured input size budget')
    output.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(output.parent).free < min_free_mib*1024**2 + size + 2048*len(files):
        raise ValueError('Insufficient free space for snapshot')
    # The source collector publishes immutable gzip files by rename. Snapshot
    # captures only the initial inventory. If retention races with this read,
    # abort and preserve the previous published snapshot.
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        target = Path(temp)/'snapshot.tar.gz'
        with tarfile.open(target,'w:gz',compresslevel=1) as tar:
            for file,name,n in files:
                with file.open('rb') as stream:
                    if os.fstat(stream.fileno()).st_size != n:
                        raise ValueError(f'Archive changed: {file}')
                    info = tarfile.TarInfo(name)
                    info.size = n
                    info.mode = 0o600
                    tar.addfile(info,stream)
        if target.stat().st_size > max_mib*1024**2:
            raise ValueError('Snapshot exceeds output size budget')
        target.chmod(0o600)
        if output.exists() and not replace:
            raise ValueError('Snapshot destination appeared during export')
        os.replace(target,output)
    return dict(archives=counts,source_bytes=size,snapshot_bytes=output.stat().st_size)


if __name__ == '__main__':
    import json
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--human',required=True)
    p.add_argument('--before',required=True)
    p.add_argument('--after',required=True)
    p.add_argument('--output',required=True)
    p.add_argument('--max-mib',type=int,default=512)
    p.add_argument('--min-free-mib',type=int,default=1024)
    p.add_argument('--replace',action='store_true')
    a=p.parse_args()
    print(json.dumps(snapshot(a.human,a.before,a.after,a.output,a.max_mib,a.min_free_mib,a.replace),indent=2))
