"""Build a portable Windows manager directory (PyInstaller required on Windows)."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=ROOT/'dist/manager')
    a=p.parse_args()
    if sys.platform!='win32':p.error('Build the Windows executable on Windows')
    output=a.output.resolve()
    if (output/'BotWarfareManager').exists():p.error('Choose a new output directory')
    cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--onedir','--console','--name','BotWarfareManager','--distpath',str(output),
         '--workpath',str(ROOT/'build/manager'),'--specpath',str(ROOT/'build/manager'),'--paths',str(ROOT/'tools/telemetry'),
         '--paths',str(ROOT/'tools/telemetry/dashboard')]
    # Include source-only assets; never bundle local archives, reports or checkpoints.
    assets=[*(ROOT/'manager/static').glob('*'),*(ROOT/'config'/n for n in ('compatibility.cfg','human-like.cfg','performance.cfg')),
            *(ROOT/'installers').glob('*.ps1')]
    assets += [f for f in (ROOT/'tools/telemetry').rglob('*')
               if f.is_file() and f.suffix in ('.py','.js','.css','.html') and not f.name.startswith('test_')
               and f.parent in (ROOT/'tools/telemetry',ROOT/'tools/telemetry/dashboard',ROOT/'tools/telemetry/dashboard/static')]
    for f in assets:
        if f.is_file() and not f.is_symlink():
            cmd+=['--add-data',str(f)+':'+f.parent.relative_to(ROOT).as_posix()]
    for mod in ('manager.desktop','manager.agent','manager.fleet','manager.schedule','export','context','store','diagnostics','policy_report','mimetypes','statistics','csv','gzip','urllib.parse','http.server','runpy'):
        cmd+=['--hidden-import',mod]
    subprocess.run([*cmd,str(ROOT/'manager_entry.py')],cwd=ROOT,check=True)
    exe=output/'BotWarfareManager/BotWarfareManager.exe'
    subprocess.run([str(exe),'--help'],check=True)
    print(exe)


if __name__=='__main__':main()
