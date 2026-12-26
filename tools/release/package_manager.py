"""Build a manager-only source package, without game/data/model files."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[2]


def inventory(root):
    root=root.resolve()
    paths=[root/x for x in ('manager_entry.py','launch-manager.cmd','launch-manager.sh')]
    paths += [p for p in (root/'manager').glob('*.py') if not p.name.startswith('test_')]
    for rel,extensions in (
        ('manager/static',{'.js','.css','.html'}),
        ('tools/telemetry',{'.py','.md','.html'}),
        ('tools/telemetry/dashboard',{'.py','.md'}),
        ('tools/telemetry/dashboard/static',{'.js','.html','.css'}),
        ('installers',{'.ps1','.sh'}),
        ('integrations/iw4madmin',{'.cs','.csproj','.json'}),
        ('integrations/hiveops',{'.json'})):
        paths.extend(p for p in (root/rel).iterdir() if p.suffix in extensions and not p.name.startswith('test_'))
    paths += [root/'config'/name for name in ('compatibility.cfg','human-like.cfg','performance.cfg')]
    paths += [root/x for x in ('tools/release/build_manager.py','tools/release/package_manager.py','docs/MANAGER.md','docs/MANAGER-WORKFLOW.md','docs/MANAGER-DESKTOP.md','docs/MANAGER-INTEGRATIONS.md','CREDITS.md')]
    for p in paths:
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):
            raise ValueError(f'Invalid package input: {p.name}')
    return sorted(set(paths))


def build(output,root=ROOT):
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    paths=inventory(root)
    with ZipFile(output,'x',ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.relative_to(root).as_posix())
        z.writestr('README.md','''# Bot Warfare Manager source preview

Run launch-manager.cmd (Windows) or sh launch-manager.sh (Linux). Requires Python 3.10+; training also needs PyTorch.

See docs/MANAGER-INTEGRATIONS.md for installation, scheduling and optional integrations. This package contains no game scripts, models or player telemetry. Install a compatible Bot Warfare runtime separately; no live settings are changed by opening this manager.
''')
    with ZipFile(output) as z:
        if z.testzip() is not None:raise ValueError('Package verification failed')
    return len(paths)+1


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    print(f'Packaged {build(a.output)} files: {a.output}')
