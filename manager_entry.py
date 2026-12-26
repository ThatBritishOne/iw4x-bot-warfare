"""Executable entry point: console manager or desktop when opened without arguments."""
import runpy
import sys
from pathlib import Path


def main():
    root=Path(__file__).resolve().parent
    args=sys.argv[1:]
    if args[:2]==['-m','manager']:
        args=args[2:]
    dashboard=root/'tools/telemetry/dashboard/server.py'
    if args and Path(args[0]).resolve()==dashboard.resolve():
        sys.argv=[str(dashboard),*args[1:]]
        sys.path.insert(0,str(dashboard.parent))
        runpy.run_path(str(dashboard),run_name='__main__')
        return 0
    from manager.__main__ import main as manager_main
    return manager_main(args or ['desktop'])


if __name__=='__main__':
    sys.exit(main())
