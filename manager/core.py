"""Local management primitives. No RCON, process control or remote writes."""
import csv
import hashlib
import io
import json
import os
import re
import stat
import tempfile
import time
import uuid
from pathlib import Path
from zipfile import ZipFile

POLICY = re.compile(r'[a-z0-9_]+_[a-z0-9_]+_policy\.csv\Z')
LABEL = re.compile(r'[a-zA-Z0-9_-]{1,64}\Z')
RUNTIME = re.compile(r'userraw/(maps/mp/bots/(?:waypoints/)?[a-zA-Z0-9_]+\.gsc|scripts/mp/bots(?:_[a-zA-Z0-9_]+)?\.gsc|scriptdata/waypoints/[a-zA-Z0-9_]+(?:\.gsc)?\.csv)\Z')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, data, mode=0o600, owner=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        if owner is not None and hasattr(os, 'geteuid') and os.geteuid() == 0:
            os.chown(tmp, *owner)
        tmp.chmod(mode)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def write_json(path, value):
    atomic(path, (json.dumps(value, indent=2, sort_keys=True) + '\n').encode())


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def safe_path(root, relative):
    path = Path(relative)
    if path.is_absolute() or '..' in path.parts or '\\' in relative or not path.parts:
        raise ValueError(f'Unsafe path: {relative}')
    target = root
    for part in path.parts:
        target = target / part
        if target.is_symlink():
            raise ValueError(f'Symlink in managed path: {target}')
    return target


def setup(data, game, log=None, history=False):
    if game is None and (log or history):
        raise ValueError('Offline workspace cannot collect console logs')
    if game is not None:
        game = Path(game).resolve(strict=True)
        if not (game/'userraw').is_dir() or (game/'userraw').is_symlink():
            raise ValueError('Choose game directory containing a real userraw directory')
    data = Path(data).resolve()
    if game is not None and (data == game or game in data.parents or data in game.parents):
        raise ValueError('Use a separate private manager directory outside the game directory')
    data.mkdir(mode=0o700, parents=True, exist_ok=True)
    if (data/'manager.json').exists():
        raise ValueError('Manager is already configured; existing settings preserved')
    log = str(Path(log).resolve()) if log else None
    cfg = dict(format=1, game=str(game) if game is not None else None, log=log, history=bool(history), days=30,
               max_mib=1024, min_free_mib=512, batch_mib=4)
    write_json(data/'manager.json', cfg)
    return cfg


def settings(data):
    cfg = read_json(data/'manager.json')
    if cfg.get('format') != 1:
        raise ValueError('Unsupported manager configuration')
    return cfg


def zip_contents(package, max_bytes):
    with ZipFile(package) as z:
        infos = z.infolist()
        if len(infos) > 4096 or sum(i.file_size for i in infos) > max_bytes:
            raise ValueError('Package exceeds limits')
        names = set()
        contents = {}
        for info in infos:
            name = info.filename
            parts = name.split('/')
            if (name.casefold() in names or any(p in ('', '.', '..') for p in parts) or '\\' in name or ':' in name
                    or stat.S_ISLNK(info.external_attr >> 16) or info.is_dir()):
                raise ValueError(f'Unsafe ZIP entry: {name}')
            names.add(name.casefold())
            contents[name] = z.read(info)
        return contents


def policy_package(package):
    content = zip_contents(package, 4*1024*1024)
    release = json.loads(content['release.json'])
    profiles = release['profile_sha256']
    ident = release['policy_id']
    checkpoint = release['checkpoint_sha256']
    if (not isinstance(ident, str) or not LABEL.fullmatch(ident) or len(ident) > 49
            or not isinstance(checkpoint, str) or not re.fullmatch(r'[0-9a-f]{64}', checkpoint)
            or not ident.endswith('-'+checkpoint[:8])):
        raise ValueError('Invalid policy identity')
    comparison = release['comparison']
    if release.get('experimental_override') is not False or comparison.get('recommended_for_live_trial') is not True:
        raise ValueError('Only approved candidate bundles can be installed')
    if set(content) != {'release.json', 'suggested.cfg'} | {'learned/'+n for n in profiles}:
        raise ValueError('Policy inventory mismatch')
    if not 1 <= len(profiles) <= 256 or 'all_all_policy.csv' not in profiles:
        raise ValueError('Missing global fallback or too many policies')
    files = {}
    for name, sha in profiles.items():
        raw = content['learned/'+name]
        if not POLICY.fullmatch(name) or len(raw)>16384 or digest(raw)!=sha:
            raise ValueError(f'Invalid profile: {name}')
        rows = list(csv.reader(io.StringIO(raw.decode('utf-8'))))
        if not 2 <= len(rows) <= 65 or rows[0] != ['BWPOLICY1', str(len(rows)-1)]:
            raise ValueError('Invalid policy header')
        seen = set()
        for row in rows[1:]:
            if (len(row)!=6 or not re.fullmatch(r'[a-z0-9_]{1,64}',row[0]) or row[0] in seen
                    or any(not re.fullmatch(r'0|[1-9][0-9]{0,2}',x) or int(x)>100 for x in row[1:])):
                raise ValueError('Invalid policy values')
            seen.add(row[0])
        if name=='all_all_policy.csv' and 'all' not in seen:
            raise ValueError('Global fallback missing all class')
        files['userraw/scriptdata/learned/'+name] = raw
    return release, files


def runtime_package(package, game):
    content = zip_contents(package, 64*1024*1024)
    manifest = json.loads(content.pop('manifest.json'))
    if manifest.get('format')!=1 or manifest.get('layout')!='loose-userraw' or set(content)!=set(manifest['sha256']):
        raise ValueError('Unsupported runtime manifest')
    for name, raw in content.items():
        if digest(raw)!=manifest['sha256'][name]:
            raise ValueError(f'Hash mismatch: {name}')
    from tools.release.public_policy import PREFIX, MARKER, PUBLIC_ID, validate
    public = manifest.get('public_policy')
    public_files = {n[len(PREFIX):]:raw for n,raw in content.items() if n.startswith(PREFIX) and n!=MARKER}
    if public is not None:
        if not isinstance(public,str) or not PUBLIC_ID.fullmatch(public) or content.get(MARKER)!=public.encode('ascii'):
            raise ValueError('Invalid public policy identity')
        maps={Path(n).name[:-7] for n in content if n.startswith('userraw/scriptdata/waypoints/') and n.endswith('_wp.csv')}
        if validate(public_files,maps)!=public_files:
            raise ValueError('Non-canonical public policy')
    elif public_files or MARKER in content:
        raise ValueError('Unlabelled bundled policy')
    files = {}
    for name, raw in content.items():
        if name.startswith('userraw/'):
            if not RUNTIME.fullmatch(name) and not (public is not None and name.startswith(PREFIX)):
                raise ValueError(f'Unsupported runtime file: {name}')
            if '/waypoints/' in name and safe_path(game,name).exists():
                continue  # never overwrite custom waypoint files
            files[name] = raw
    if public is not None:
        learned=safe_path(game,PREFIX.rstrip('/'))
        existing=[p for p in learned.glob('*_policy.csv') if p.is_file()]
        if existing and not safe_path(game,MARKER).is_file():
            raise ValueError('Existing private policies: use an explicit private deployment instead')
        for p in existing:
            if POLICY.fullmatch(p.name) and PREFIX+p.name not in files:
                files[PREFIX+p.name]=None
    required = {'userraw/maps/mp/bots/_bot.gsc','userraw/maps/mp/bots/_bot_internal.gsc','userraw/scripts/mp/bots.gsc','userraw/scripts/mp/bots_adapter_iw4x.gsc'}
    if not required <= files.keys():
        raise ValueError('Missing runtime files')
    return files


def merge_config(raw, updates):
    text = raw.decode('utf-8-sig')
    keys = set(updates)
    result = []
    for line in text.splitlines(keepends=True):
        m = re.match(r'^\s*set(?:a)?\s+(\S+)\s+', line, re.I)
        if not m or m[1].lower() not in keys:
            result.append(line)
    body = ''.join(result)
    newline = '\r\n' if '\r\n' in text else '\n'
    if body and not body.endswith(('\r','\n')):
        body += newline
    for key, value in updates.items():
        if not re.fullmatch(r'bots_[a-z0-9_]+',key) or not re.fullmatch(r'[a-zA-Z0-9_. -]{1,64}',str(value)):
            raise ValueError('Unsafe configuration value')
        body += f'set {key} "{value}"'+newline
    return (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+body.encode()


def file_state(path):
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f'Not a regular file: {path}')
    s = path.stat()
    return dict(sha256=digest(path.read_bytes()), mode=stat.S_IMODE(s.st_mode), owner=[s.st_uid,s.st_gid])


def ensure_parent(path, game):
    missing=[]
    p=path.parent
    while not p.exists():
        missing.append(p)
        p=p.parent
    owner=(p.stat().st_uid,p.stat().st_gid)
    mode=stat.S_IMODE(p.stat().st_mode)
    for folder in reversed(missing):
        folder.mkdir(mode=mode)
        if hasattr(os,'geteuid') and os.geteuid()==0:
            os.chown(folder,*owner)
        folder.chmod(mode)
    return owner


def restore(data, game, tx):
    record=read_json(tx/'transaction.json')
    if record['game']!=str(game) or record['status'] not in ('pending','applied'):
        raise ValueError('Transaction is not recoverable for this game')
    for p in (data/'backups').glob('*/transaction.json'):
        other=read_json(p)
        if other['id']!=record['id'] and other['status'] in ('pending','applied') and other['created_ns']>record['created_ns']:
            raise ValueError('Roll back newer transactions first')
    for entry in record['entries']:
        target=safe_path(game,entry['path'])
        current=file_state(target)
        old=entry['old']
        allowed={old['sha256'] if old else None,entry['new']}
        if (current['sha256'] if current else None) not in allowed:
            raise ValueError(f'File changed since deployment: {entry["path"]}; refusing rollback')
        if old and digest((tx/'files'/entry['path']).read_bytes())!=old['sha256']:
            raise ValueError('Corrupt backup')
    for entry in reversed(record['entries']):
        target=safe_path(game,entry['path'])
        old=entry['old']
        if old:
            atomic(target,(tx/'files'/entry['path']).read_bytes(),old['mode'],old['owner'])
        else:
            target.unlink(missing_ok=True)
    record['status']='rolled_back'
    write_json(tx/'transaction.json',record)
    return record


def transaction(data, game, changes, action, detail=None):
    root=data/'backups'
    root.mkdir(exist_ok=True)
    for p in root.glob('*/transaction.json'):
        if read_json(p)['status']=='pending':
            raise ValueError(f'Recover pending transaction first: {p.parent.name}')
    tx=root/uuid.uuid4().hex
    tx.mkdir(mode=0o700)
    entries=[]
    for name, content in sorted(changes.items()):
        target=safe_path(game,name)
        old=file_state(target)
        if old:
            atomic(tx/'files'/name,target.read_bytes())
        entries.append(dict(path=name,old=old,new=digest(content) if content is not None else None))
    record=dict(id=tx.name,game=str(game),action=action,detail=detail,status='pending',entries=entries,created_ns=time.time_ns())
    write_json(tx/'transaction.json',record)
    try:
        for entry in entries:
            name=entry['path']
            target=safe_path(game,name)
            if file_state(target)!=entry['old']:
                raise ValueError(f'File changed during transaction: {name}')
            value=changes[name]
            if value is None:
                target.unlink(missing_ok=True)
            else:
                owner=ensure_parent(target,game)
                old=entry['old']
                atomic(target,value,old['mode'] if old else 0o644,old['owner'] if old else owner)
        record['status']='applied'
        write_json(tx/'transaction.json',record)
    except BaseException:
        restore(data,game,tx)
        raise
    return dict(transaction=tx.name,action=action,files=len(entries),detail=detail)


def deploy(data, game, package, influence=10):
    if not 0 <= influence <= 50:
        raise ValueError('Influence must be within 0–50 for managed trials')
    release, files=policy_package(package)
    # Unique runtime ID separates even two deployments of the same checkpoint.
    experiment=release['policy_id']+'-r'+uuid.uuid4().hex[:10]
    learned=safe_path(game,'userraw/scriptdata/learned')
    for p in learned.glob('*_policy.csv'):
        if POLICY.fullmatch(p.name) and p.relative_to(game).as_posix() not in files:
            files[p.relative_to(game).as_posix()]=None
    marker='userraw/scriptdata/learned/public_policy.id'
    if safe_path(game,marker).exists():
        files[marker]=None
    name='userraw/botwarfare.cfg'
    cfg=safe_path(game,name)
    files[name]=merge_config(cfg.read_bytes() if cfg.exists() else b'',{
        'bots_learned_policy':'1','bots_learned_policy_influence':str(influence),
        'bots_policy_diag':'1','bots_policy_id':experiment})
    return transaction(data,game,files,'deploy',dict(policy_id=release['policy_id'],experiment=experiment,influence=influence))


def next_experiment(raw):
    matches=re.findall(r'^\s*set(?:a)?\s+bots_policy_id\s+"?([a-zA-Z0-9_-]+)',raw.decode('utf-8-sig'),re.M|re.I)
    if not matches or matches[-1]=='unlabelled':
        return None
    base=re.sub(r'-r[0-9a-f]{10}$','',matches[-1])
    if not LABEL.fullmatch(base) or len(base)>49:
        raise ValueError('Policy ID too long to create a new experiment')
    return base+'-r'+uuid.uuid4().hex[:10]
