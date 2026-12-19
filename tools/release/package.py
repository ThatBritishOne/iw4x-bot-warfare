"""Build a portable loose-script runtime ZIP from the checked-out mod."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT=Path(__file__).resolve().parents[2]


def inventory(root):
    paths=[]
    for directory, suffix, prefix in [('maps/mp/bots','.gsc','userraw/'),('scripts/mp','.gsc','userraw/'),
                                      ('scriptdata/waypoints','.csv','userraw/'),('config','.cfg','')]:
        for p in (root/directory).rglob('*'):
            if p.is_file() and p.suffix==suffix and not p.is_symlink():
                if p.resolve().is_relative_to(root.resolve()):
                    paths.append((p,prefix+p.relative_to(root).as_posix()))
    for name in ['CHANGELOG.md','CREDITS.md','docs/INSTALL.md','docs/CONFIGURATION.md','docs/LEARNING.md',
                 'docs/RELEASE.md','docs/DIAGNOSTICS.md','scriptdata/bot_personalities.example.csv',
                 'tools/telemetry/PHASE12.md','tools/telemetry/DATASET.md','tools/telemetry/MODEL_EXPORT.md',
                 'tools/telemetry/POLICY_DIAGNOSTICS.md','scriptdata/waypoints/README.md','botwarfare-phase12.example.cfg']:
        p=root/name
        if p.is_file() and not p.is_symlink(): paths.append((p,name))
    names={n for _,n in paths}
    if not {'userraw/maps/mp/bots/_bot.gsc','userraw/maps/mp/bots/_bot_internal.gsc',
            'userraw/scripts/mp/bots.gsc','userraw/scripts/mp/bots_adapter_iw4x.gsc'}<=names:
        raise ValueError('Missing core scripts')
    if not any(n.startswith('userraw/scriptdata/waypoints/') for n in names):
        raise ValueError('Missing waypoint CSVs')
    return sorted(paths,key=lambda item:item[1])


def build(output,root=ROOT):
    output=Path(output)
    if output.exists(): raise FileExistsError(output)
    paths=inventory(root)
    manifest={}
    def add(z,n,data):
        info=ZipInfo(n,date_time=(1980,1,1,0,0,0))
        info.compress_type=ZIP_DEFLATED; info.external_attr=0o100644<<16
        z.writestr(info,data)
    try:
        with ZipFile(output,'x') as z:
            for p,n in paths:
                data=p.read_bytes()
                manifest[n]=hashlib.sha256(data).hexdigest()
                add(z,n,data)
            add(z,'manifest.json',json.dumps({'format':1,'layout':'loose-userraw','sha256':manifest},indent=2).encode())
        with ZipFile(output) as z:
            assert z.testzip() is None
            assert all(hashlib.sha256(z.read(n)).hexdigest()==sha for n,sha in manifest.items())
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return len(manifest)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    print(f'Packaged {build(a.output)} files: {a.output}')
