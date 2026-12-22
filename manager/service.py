"""Install one per-registration systemd collector, without touching legacy jobs."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import re
from . import core

ROOT = Path(__file__).resolve().parents[1]


def quote(value):
    value=str(value)
    if any(c in value for c in '\r\n\x00'):
        raise ValueError('Invalid service path')
    return '"'+value.replace('\\','\\\\').replace('"','\\"').replace('%','%%').replace('$','$$')+'"'


def unit(data, system_user=None, agent=False, port=8767):
    if agent and not 1024<=port<=65535:
        raise ValueError("Invalid agent port")
    if system_user and (not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_-]*',system_user) or system_user=='root'):
        raise ValueError('Invalid non-root service user')
    workdir=str(ROOT)
    if workdir!=workdir.strip() or any(c in workdir for c in '\r\n\x00\\'):
        raise ValueError('Unsupported checkout path for systemd')
    name=('bot-warfare-agent-' if agent else 'bot-warfare-')+hashlib.sha256(str(data).encode()).hexdigest()[:12]+'.service'
    command=['agent','--port',str(port)] if agent else ['run','--interval','60']
    content=('[Unit]\nDescription=Bot Warfare '+('loopback agent' if agent else 'telemetry collector')+'\n'
             '[Service]\nType=simple\n'+(f'User={system_user}\n' if system_user else '')+'WorkingDirectory='+workdir.replace('%','%%')+'\nExecStart='+
             ' '.join(map(quote,[sys.executable,'-m','manager','--data',data,*command]))+
             '\nRestart=on-failure\nRestartSec=10\nNice=10\nUMask=0077\nNoNewPrivileges=true\n'
             '[Install]\nWantedBy='+('multi-user.target' if system_user else 'default.target')+'\n')
    return name,content


def manage(data, action, system_user=None, agent=False, port=8767):
    if not sys.platform.startswith('linux'):
        raise ValueError('Automatic registration currently requires Linux systemd')
    if system_user:
        import pwd
        if os.geteuid()!=0 or not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_-]*',system_user):
            raise ValueError('System service requires root and an explicit non-root service user')
        account=pwd.getpwnam(system_user)
        if account.pw_uid==0 or data.stat().st_uid!=account.pw_uid or (data/'manager.json').stat().st_uid!=account.pw_uid:
            raise ValueError('Manager directory and config must belong to the selected non-root service account')
        directory=Path('/etc/systemd/system')
        scope=[]
    else:
        if os.geteuid()==0:
            raise ValueError('Root must use --system-user with an existing non-root account')
        directory=Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))/'systemd/user'
        scope=['--user']
    name,content=unit(data,system_user,agent,port)
    path=directory/name
    def ctl(*args):
        subprocess.run(['systemctl',*scope,*args],check=True)
    if action=='install':
        if path.exists() and path.read_text()!=content:
            raise ValueError('Existing unit differs; refusing to overwrite')
        core.atomic(path,content.encode(),0o644)
        ctl('daemon-reload')
        ctl('enable','--now',name)
    elif action=='remove':
        if not path.is_file() or path.read_text()!=content:
            raise ValueError('Managed unit missing or changed; refusing removal')
        ctl('disable','--now',name)
        path.unlink()
        ctl('daemon-reload')
    else:
        ctl('status',name,'--no-pager')
    return dict(unit=name,action=action)
