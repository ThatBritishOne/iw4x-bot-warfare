"""Portable CI runner: Python stdlib tests and optional ML and JS tests."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--torch',action='store_true',help='Include PyTorch tests (install torch first)')
    p.add_argument('--node',action='store_true',help='Include JavaScript smoke test (install Node first)')
    a=p.parse_args()
    for rel in ('tools/telemetry','tools/telemetry/dashboard','tools/performance','tools/release'):
        cwd=ROOT/rel
        modules=[f.stem for f in sorted(cwd.glob('test_*.py'))
                 if a.torch or f.stem not in ('test_candidate_torch','test_export_model')]
        subprocess.run([sys.executable,'-m','unittest',*modules],cwd=cwd,check=True)
    subprocess.run([sys.executable,'-m','unittest','manager.test_manager','manager.test_lifecycle','manager.test_agent','manager.test_phase15'],cwd=ROOT,check=True)
    if a.node:
        subprocess.run(['node','test_dashboard_ui.js'],cwd=ROOT/'tools/telemetry/dashboard',check=True)

if __name__=='__main__':main()
