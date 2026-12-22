"""Single-pass bounded collector compatible with existing CSV archives.

A learned start must match a fresh successful policy-load marker. The manager
never guesses a model from filenames, configuration or a previous match.
"""
import gzip
import copy
import hashlib
import io
import os
import re
import shutil
import sys
import time
from collections import defaultdict
from pathlib import Path

from .core import atomic, read_json, write_json, LABEL, safe_path

# Existing validated exporters remain the only CSV schema implementation.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'/'telemetry'))
from export import export
from context import export_context

START = re.compile(r'^(BWTELEMETRY|BWBASELINE|BWLEARNED)\|([123])\|start\|([a-zA-Z0-9_]{1,64})\|([a-zA-Z0-9_]{1,64})\s*$')
ARCHIVE = re.compile(r'\d+-\d+-[0-9a-f]{20}\.csv\.gz\Z')
MARKERS = ('BWTELEMETRY|','BWBASELINE|','BWLEARNED|','BWCONTEXT|')


def log_path(cfg, prior=None):
    if cfg['log']:
        return Path(cfg['log'])
    if not cfg['game']:
        raise ValueError('Offline workspace has no game console')
    game=Path(cfg['game'])
    options=[safe_path(game,p) for p in ('userraw/logs/console_mp.log','userraw/console_mp.log')]
    valid=[p for p in options if p.is_file()]
    if not valid:
        raise ValueError('No console_mp.log found; start IW4x or specify --log during setup')
    return max(valid,key=lambda p:(p.stat().st_mtime_ns,str(p)==prior))


def policy_load(line):
    fields={}
    for item in line.partition('BWPOLICY|load|')[2].strip().split('|'):
        key, sep, val=item.partition('=')
        if not sep or key in fields:
            return None
        fields[key]=val
    if (not LABEL.fullmatch(fields.get('id','')) or fields['id']=='unlabelled'
            or not re.fullmatch(r'[a-zA-Z0-9_]{1,64}',fields.get('map',''))
            or not re.fullmatch(r'[a-zA-Z0-9_]{1,64}',fields.get('mode',''))
            or not fields.get('global','').isdigit() or not 1<=int(fields['global'])<=64
            or not fields.get('influence','').isdigit() or not 0<=int(fields['influence'])<=100):
        return None
    return [fields['id'],fields['map'],fields['mode'],fields['influence']]


def route(lines, state):
    batches=defaultdict(list)
    unknown=0
    streams=state.setdefault('streams',{})
    for line in lines:
        line=re.sub(r'^\s*\[\s*\d+\]\s*','',line, count=1).lstrip()
        if line.startswith('BWPOLICY|load|'):
            state['pending_policy']=policy_load(line)
            state.pop('observed_policy',None)
            streams.pop('BWLEARNED',None)
            continue
        m=START.fullmatch(line)
        if m:
            kind,version,mapname,mode=m.groups()
            state['segment']=state.get('segment',0)+1
            marker='|'.join((version,'start',mapname,mode))
            cohort={'BWTELEMETRY':'human','BWBASELINE':'baseline','BWLEARNED':None}[kind]
            if kind in ('BWBASELINE','BWLEARNED'):
                streams.pop('BWLEARNED' if kind=='BWBASELINE' else 'BWBASELINE',None)
                pending=state.pop('pending_policy',None)
                if kind=='BWLEARNED' and pending and pending[1:3]==[mapname,mode]:
                    # Influence is part of the cohort, even for unmanaged installs.
                    cohort='learned-'+pending[0]+'-i'+pending[3]
                    state['observed_policy']=dict(id=pending[0],map=mapname,mode=mode,influence=int(pending[3]),cohort=cohort)
                else:
                    state.pop('observed_policy',None)
            if kind=='BWTELEMETRY':
                # Human start also invalidates a bot stream from an earlier map.
                for bot in ('BWBASELINE','BWLEARNED'):
                    if bot in streams and streams[bot][1].split('|')[2:]!=[mapname,mode]:
                        streams.pop(bot)
            streams[kind]=[cohort,marker,state['segment']]
            continue
        for prefix in MARKERS:
            if not line.startswith(prefix):
                continue
            kind=prefix[:-1]
            ctx=streams.get('BWTELEMETRY' if kind=='BWCONTEXT' else kind)
            if not ctx or not ctx[0]:
                unknown+=1
            else:
                cohort='context' if kind=='BWCONTEXT' else ctx[0]
                batches[(cohort,ctx[1],ctx[2])].append(line)
            break
    outputs={}
    accepted=rejected=0
    for (cohort,marker,segment), records in batches.items():
        buf=io.StringIO()
        if cohort=='context':
            a,r=export_context(records,buf,initial_context=marker,initial_segment=segment)
        else:
            a,r=export(records,buf,initial_context=marker,initial_segment=segment,
                       baseline=cohort=='baseline',learned=cohort.startswith('learned-'))
        accepted+=a
        rejected+=r
        if a:
            value=buf.getvalue()
            outputs[cohort]=outputs.get(cohort,'')+ (value.split('\n',1)[1] if cohort in outputs else value)
    return outputs,accepted,rejected,unknown


def anchor(stream, offset):
    stream.seek(max(0,offset-256))
    return hashlib.sha256(stream.read(min(offset,256))).hexdigest()


def prune(root, cfg):
    archives=[p for p in root.glob('*/archives/*.csv.gz') if ARCHIVE.fullmatch(p.name) and p.is_file() and not p.is_symlink() and not p.parent.is_symlink() and not p.parent.parent.is_symlink()]
    inventory=sorted(((p,p.stat()) for p in archives), key=lambda pair:pair[1].st_mtime)
    total=sum(s.st_size for _,s in inventory)
    removed=0
    for p,s in inventory:
        if s.st_mtime>=time.time()-cfg['days']*86400 and total<=cfg['max_mib']*1024**2:
            continue
        p.unlink()
        total-=s.st_size
        removed+=1
    return removed


def collect(data,cfg):
    """Caller holds manager lock. Per-source checkpoints prevent replay on path switches."""
    root=safe_path(data,'telemetry')
    path=safe_path(data,'collector.json')
    saved=read_json(path) if path.exists() else {'sources':{}}
    if shutil.disk_usage(data).free < cfg['min_free_mib']*1024**2:
        return {'status':'paused','reason':'insufficient free disk space'}
    source=log_path(cfg,saved.get('active'))
    key=str(source.resolve())
    previous=saved.get('active')
    # Drain a readable previous path before switching. Never silently relabel it.
    if previous and previous!=key:
        old=Path(previous)
        checkpoint=saved['sources'].get(previous,{})
        if old.is_file() and old.stat().st_size>checkpoint.get('offset',0):
            with old.open('rb') as stream:
                stream.seek(checkpoint.get('offset',0))
                remainder=stream.read(cfg['batch_mib']*1024**2)
            if b'\n' in remainder or len(remainder)==cfg['batch_mib']*1024**2:
                source=old
                key=previous
    with source.open('rb') as f:
        s=os.fstat(f.fileno())
        identity=[s.st_dev,s.st_ino]
        state=saved['sources'].get(key)
        # If the same inode was renamed between known locations, reuse its most advanced valid checkpoint.
        same=max((v for v in saved['sources'].values() if v['identity']==identity and v['offset']<=s.st_size and anchor(f,v['offset'])==v['anchor']),key=lambda v:v['offset'],default=None)
        if same:
            state=copy.deepcopy(same)
        if (state is None or state['identity']!=identity or state['offset']>s.st_size or anchor(f,state['offset'])!=state['anchor']):
            # On first-ever adoption start at EOF unless explicitly importing.
            # After rotation always read the new generation from its beginning.
            offset=s.st_size if not saved['sources'] and not cfg['history'] else 0
            state=dict(identity=identity,offset=offset,anchor=anchor(f,offset),generation=time.time_ns(),streams={},segment=0)
        offset=state['offset']
        saved['sources'][key]=state
        saved['active']=key
        # Persist generation before any archive publication; retries use identical names.
        write_json(path,saved)
        f.seek(offset)
        raw=f.read(cfg['batch_mib']*1024**2)
        end=raw.rfind(b'\n')+1
        if not end:
            if len(raw)==cfg['batch_mib']*1024**2:
                raise ValueError('Console line exceeds batch limit')
            return dict(status='idle',source=key,offset=offset,accepted=0,expired_archives=prune(root,cfg))
        raw=raw[:end]
        new_offset=offset+end
        new_anchor=anchor(f,new_offset)
    outputs,accepted,rejected,unknown=route(raw.decode('utf-8',errors='replace').splitlines(),state)
    name=f'{state["generation"]}-{offset}-{hashlib.sha256(raw).hexdigest()[:20]}.csv.gz'
    for cohort,text in outputs.items():
        dest=safe_path(root,cohort+'/archives/'+name)
        compressed=gzip.compress(text.encode(),mtime=0)
        if len(compressed)>cfg['max_mib']*1024**2:
            raise ValueError('Archive exceeds configured budget')
        if dest.exists():
            if gzip.decompress(dest.read_bytes())!=text.encode():
                raise ValueError('Archive already exists with different contents')
        else:
            atomic(dest,compressed)
    state.update(offset=new_offset,anchor=new_anchor)
    result=dict(status='collected',source=key,offset=new_offset,accepted=accepted,rejected=rejected,unattributed=unknown)
    result['collected_at_unix']=int(time.time())
    totals=saved.setdefault('totals',{})
    for count in ('accepted','rejected','unattributed'):
        totals[count]=totals.get(count,0)+result[count]
    saved['last']=result
    write_json(path,saved)
    result['expired_archives']=prune(root,cfg)
    return result
