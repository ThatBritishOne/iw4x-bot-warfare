"""Opt-in, offline-only candidate scheduling. Never promotes or deploys models."""
import re
import time
import uuid
from pathlib import Path

from . import core, lifecycle


def configuration(data, reference, reference_data, hours=24, minimum=10, epochs=40, patience=6, threads=2, device='auto'):
    if core.settings(data)['game'] is not None:
        raise ValueError('Scheduled training requires a separate offline workspace')
    if not (1 <= hours <= 168 and 1 <= minimum <= 10000 and 1 <= epochs <= 200 and 1 <= patience <= 30 and 1 <= threads <= 8 and device in ('auto','cpu','cuda')):
        raise ValueError('Invalid schedule limits')
    reference=Path(reference).resolve(strict=True)
    reference_data=Path(reference_data).resolve(strict=True)
    files=[reference,reference_data/'report.json',*(reference_data/(s+'.jsonl') for s in ('train','validation','test'))]
    if not all(p.is_file() for p in files):
        raise ValueError('Provide trusted reference checkpoint and its exact dataset')
    cfg=dict(format=1,enabled=True,reference=str(reference),reference_data=str(reference_data),
             reference_hashes={str(p):lifecycle.file_hash(p) for p in files},hours=hours,minimum=minimum,
             epochs=epochs,patience=patience,threads=threads,device=device)
    core.write_json(data/'schedule.json',cfg)
    return {'enabled':True,'hours':hours,'minimum_new_archives':minimum,'reference':str(reference)}


def view(data):
    path=data/'schedule.json'
    cfg=core.read_json(path) if path.exists() else {'enabled':False}
    # Do not expose reference paths or hashes in the read-only UI.
    state=data/'schedule-state.json'
    return {'settings':{k:v for k,v in cfg.items() if k not in ('reference','reference_data','reference_hashes')},
            'last':core.read_json(state) if state.exists() else None}


def disable(data):
    p=data/'schedule.json'
    if p.exists():
        cfg=core.read_json(p);cfg['enabled']=False;core.write_json(p,cfg)
    return {'enabled':False}


def tick(data, now=None):
    if core.settings(data)['game'] is not None:
        raise ValueError('Scheduled training requires an offline workspace')
    now=int(time.time()) if now is None else int(now)
    guard=data/'.schedule.lock'
    try:guard.mkdir()
    except FileExistsError:return {'status':'busy'}
    try:
        path=data/'schedule.json'
        cfg=core.read_json(path) if path.exists() else {}
        if not cfg.get('enabled'):return {'status':'disabled'}
        if cfg.get('format')!=1:raise ValueError('Unsupported schedule format')
        p=data/'schedule-state.json'
        state=core.read_json(p) if p.exists() else {}
        if now-state.get('attempted_at',0)<cfg['hours']*3600:return {'status':'not_due'}
        # Count archive identities, not rows. Preserve the exact successfully trained inventory.
        names={f.name for f in lifecycle.sources(data,'human')}
        previous=set(state.get('trained_archives',[]))
        if len(names-previous)<cfg['minimum']:return {'status':'insufficient_new_archives','new_archives':len(names-previous)}
        if len(names)>20000:raise ValueError('Too many training archives')
        if any(lifecycle.file_hash(f)!=sha for f,sha in cfg['reference_hashes'].items()):
            raise ValueError('Reference changed; review and reconfigure schedule')
        if (data/'.training.lock').exists():return {'status':'training_busy'}
        name='auto-'+time.strftime('%Y%m%d-%H%M%S',time.gmtime(now))+'-'+uuid.uuid4().hex[:8]
        state.update(attempted_at=now,job=name,status='running')
        core.write_json(p,state)
        try:
            result=lifecycle.train(data,name,cfg['reference'],cfg['reference_data'],cfg['epochs'],cfg['patience'],cfg['device'],cfg['threads'],True)
            inventory=core.read_json(data/'jobs'/name/'snapshot.json')
            state.update(status='review',trained_archives=sorted(inventory),eligible=bool(result['comparison'].get('recommended_for_live_trial')))
        except Exception:
            state.update(status='failed')
            raise
        finally:
            core.write_json(p,state)
        return {'status':'review','job':name,'eligible':state['eligible']}
    finally:
        guard.rmdir()
