"""Read-only multi-registration status; no cross-server writes or implicit pooling."""
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from . import core
from .client import LocalClient, RemoteClient


def load(path):
    path=Path(path).resolve(strict=True)
    if path.stat().st_size>65536:raise ValueError('Fleet file too large')
    cfg=core.read_json(path)
    if cfg.get('format')!=1 or not isinstance(cfg.get('servers'),list) or not 1<=len(cfg['servers'])<=32:
        raise ValueError('Expected 1–32 registrations, format 1')
    seen=set();ports=set();workspaces=set()
    for entry in cfg['servers']:
        name=entry.get('name','')
        if not core.LABEL.fullmatch(name) or name in seen:raise ValueError('Invalid or duplicate server name')
        seen.add(name)
        if entry.get('kind')=='local' and set(entry)=={'name','kind','workspace'}:
            root=Path(entry['workspace']).expanduser()
            if not root.is_absolute():raise ValueError('Use absolute workspace paths')
            root=root.resolve()
            if root in workspaces:raise ValueError('Duplicate workspace')
            workspaces.add(root)
        elif entry.get('kind')=='agent' and set(entry)=={'name','kind','port','token_file'}:
            port=entry['port'];token=Path(entry['token_file']).expanduser()
            if type(port) is not int or not 1024<=port<=65535 or port in ports or not token.is_absolute():raise ValueError('Invalid or duplicate forwarded port or token path')
            ports.add(port)
        else:raise ValueError('Invalid registration fields')
    return cfg['servers']


def client(entry):
    if entry['kind']=='local':return LocalClient(entry['workspace'])
    p=Path(entry['token_file']).expanduser()
    if p.is_symlink() or not p.is_file() or p.stat().st_size>256:raise ValueError('Invalid private token file')
    if os.name!='nt' and p.stat().st_mode & 0o077:raise ValueError('Token file must not be group/world accessible')
    return RemoteClient(entry['port'],p.read_text().strip())


def inspect(entry):
    try:
        c=client(entry)
        s=c.run('status') if entry['kind']=='local' else c.request('GET','monitor')
        if entry['kind']=='agent' and s.get('format')!=1:raise ValueError('Unsupported monitor API')
        # Explicit allowlist, no filesystem paths, grants, token or raw logs.
        return {'name':entry['name'],'available':True,**{k:s.get(k) for k in ('runtime_present','observed_policy','log_age_seconds','totals','cohorts')}}
    except (OSError,ValueError,KeyError,TypeError):
        return {'name':entry['name'],'available':False,'error':'Registration unavailable; inspect locally'}


def status(path):
    entries=load(path)
    with ThreadPoolExecutor(max_workers=min(4,len(entries))) as pool:
        return {'format':1,'servers':list(pool.map(inspect,entries))}
