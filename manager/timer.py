"""Optional Linux user timer invoking an existing offline schedule."""
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from . import core, service

ROOT=Path(__file__).resolve().parents[1]


def units(data):
    name='bot-warfare-training-'+hashlib.sha256(str(data).encode()).hexdigest()[:12]
    command=' '.join(map(service.quote,[sys.executable,'-m','manager','--data',data,'schedule','tick']))
    workdir=str(ROOT)
    if any(c in workdir for c in '\r\n\x00\\') or workdir!=workdir.strip():
        raise ValueError('Unsupported checkout path')
    return {name+'.service':('[Unit]\nDescription=Bot Warfare offline candidate training\n[Service]\nType=oneshot\n'
            'WorkingDirectory='+workdir.replace('%','%%')+'\nExecStart='+command+'\nNice=15\nUMask=0077\nNoNewPrivileges=true\n'),
            name+'.timer':('[Unit]\nDescription=Check Bot Warfare candidate schedule\n[Timer]\nOnCalendar=*:0/15\nPersistent=true\n'
                           '[Install]\nWantedBy=timers.target\n')}


def manage(data,action):
    files=units(data)
    if action=='plan':return files
    if not sys.platform.startswith('linux') or os.geteuid()==0:raise ValueError('Use a non-root Linux systemd user session')
    directory=Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))/'systemd/user'
    timer=next(k for k in files if k.endswith('.timer'))
    def ctl(*args):subprocess.run(['systemctl','--user',*args],check=True)
    if action=='install':
        if core.settings(data)['game'] is not None or not core.read_json(data/'schedule.json').get('enabled'):
            raise ValueError('Configure an enabled offline schedule first')
        for n,c in files.items():
            p=directory/n
            if p.exists() and p.read_text()!=c:raise ValueError('Existing unit differs')
        for n,c in files.items():core.atomic(directory/n,c.encode(),0o644)
        ctl('daemon-reload');ctl('enable','--now',timer)
    elif action=='remove':
        for n,c in files.items():
            p=directory/n
            if not p.exists() or p.read_text()!=c:raise ValueError('Existing unit missing or differs')
        ctl('disable','--now',timer)
        # Disabling timer does not terminate a running training job.
        for n in files:(directory/n).unlink()
        ctl('daemon-reload')
    else:ctl('status',timer,'--no-pager')
    return {'action':action,'timer':timer}
