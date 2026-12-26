"""Private archive migration, reproducible training jobs and model releases."""
import gzip
import os
import csv
import hashlib
from pathlib import Path
import shutil
import tempfile
import time
import re
import subprocess
import sys
from contextlib import contextmanager

from . import core, collector

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'tools' / 'telemetry'
MAX_COPY = 512 * 1024**2


def label(value):
    if not core.LABEL.fullmatch(value) or len(value) > 40:
        raise ValueError('Use a label of 1–40 letters, digits, underscores or hyphens')
    return value


def archive_paths(root):
    root = Path(root)
    if (root/'archives').is_dir():
        root = root/'archives'
    return sorted(p for p in root.glob('*.csv.gz') if collector.ARCHIVE.fullmatch(p.name) and p.is_file())


def sources(data, cohort):
    return archive_paths(data/'legacy'/cohort) + archive_paths(data/'telemetry'/cohort)


def cohorts(data):
    return sorted({p.name for root in ('legacy','telemetry') for p in (data/root).glob('*')
                   if p.is_dir() and re.fullmatch(r"[a-zA-Z0-9_-]{1,96}",p.name) and sources(data,p.name)})


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024**2), b''):
            h.update(block)
    return h.hexdigest()


def copy_archives(paths, target, limit=MAX_COPY):
    """Keep archive IDs intact; reject conflicting names rather than re-ID matches."""
    target.mkdir(parents=True, exist_ok=True)
    inventory = {}
    total = 0
    for path in paths:
        size = path.stat().st_size
        total += size
        if total > limit or len(inventory) >= 20000:
            raise ValueError('Archive snapshot exceeds budget')
        if shutil.disk_usage(target).free < size + 512*1024**2:
            raise ValueError('Insufficient disk space')
        raw = path.read_bytes()
        if len(raw) != size or len(raw) > limit:
            raise ValueError('Archive changed during copy')
        sha = core.digest(raw)
        out = target/path.name
        if out.exists():
            if file_hash(out) != sha:
                raise ValueError(f'Conflicting archive identity: {path.name}')
        else:
            core.atomic(out,raw)
        inventory[path.name] = sha
    return inventory


def import_legacy(data, source, cohort, confirmed=False):
    if not confirmed:
        raise ValueError('Confirm the source is an independent, frozen historical cohort')
    label(cohort)
    if cohort not in ('human','baseline','context') and not cohort.startswith('learned-'):
        raise ValueError('Use human, baseline, context or learned-<label>')
    paths = archive_paths(source)
    if not paths:
        raise ValueError('No recognised archives')
    root = data/'legacy'
    root.mkdir(exist_ok=True)
    # Prevent accidental duplication across imported cohorts, including reruns.
    # The same console batch may legitimately contain human and bot records.
    if cohort.startswith('learned-'):
        other = {p.name for c in cohorts(data) if c.startswith('learned-') and c != cohort for p in sources(data,c)}
        if any(p.name in other for p in paths):
            raise ValueError('Archive already belongs to another learned cohort')
    kind = 'learned' if cohort.startswith('learned-') else cohort
    for path in paths:
        with gzip.open(path,'rt',encoding='utf-8',newline='') as f:
            reader = csv.DictReader(f)
            fields=set(reader.fieldnames or ())
            required={'map','segment','gametype','connection_id','time_ms'}
            if kind=='context':
                required|={'air_threat','roof','streak'}
            else:
                required|={'x','y','z','vx','vy','vz','weapon_class'}
            if not required<=fields or (kind!='context' and 'air_threat' in fields):
                raise ValueError(f'Invalid archive schema: {path.name}')
            rows=0
            for row in reader:
                rows+=1
                if kind != 'context' and (row.get('cohort') or 'human') != kind:
                    raise ValueError(f'Wrong cohort: {path.name}')
            if not rows:
                raise ValueError(f'Empty archive: {path.name}')
    destination = root/cohort
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage=Path(tmp)/cohort
        inventory=copy_archives(paths,stage/'archives')
        # Detect same-name conflicts with live collector before publication.
        for p in archive_paths(data/'telemetry'/cohort):
            if p.name in inventory and file_hash(p)!=inventory[p.name]:
                raise ValueError('Conflicting managed archive')
        existing={p.name:file_hash(p) for p in archive_paths(destination)}
        if any(name in existing and existing[name]!=sha for name,sha in inventory.items()):
            raise ValueError('Conflicting historical archive identity')
        if not destination.exists():
            stage.rename(destination)
        else:
            # Each publication is atomic; on interruption, repeat the same import.
            for p in archive_paths(stage):
                if p.name not in existing:
                    core.atomic(destination/'archives'/p.name,p.read_bytes())
        merged=existing | inventory
        core.write_json(destination/'import.json',dict(source=str(Path(source).resolve()),cohort=cohort,sha256=merged,
                                                imported_at=int(time.time()),provenance='operator-labelled historical snapshot'))
    return dict(cohort=cohort,archives=len(merged),new_archives=len(set(inventory)-set(existing)),source_preserved=True)


@contextmanager
def job_lock(data):
    p=data/'.training.lock'
    try:
        p.mkdir()
    except FileExistsError:
        raise ValueError('Training already active or stale lock; inspect jobs before clearing')
    try:
        yield
    finally:
        p.rmdir()


def command(script, *args, log):
    interpreter=sys.executable
    if getattr(sys,'frozen',False):
        interpreter=os.environ.get('BW_TRAINING_PYTHON','')
        if not interpreter or not Path(interpreter).is_absolute() or not Path(interpreter).is_file():
            raise ValueError('Set BW_TRAINING_PYTHON to an absolute Python executable with PyTorch installed')
    with log.open('a',encoding='utf-8') as stream:
        subprocess.run([interpreter,str(TOOLS/script),*map(str,args)],cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,check=True)


def train(data, name, reference, reference_data, epochs=40, patience=6, device='auto', threads=2, confirmed=False):
    label(name)
    if not confirmed:
        raise ValueError('Confirm this is offline training on a suitable machine')
    if not (1<=epochs<=200 and 1<=patience<=30 and 1<=threads<=8):
        raise ValueError('Training limits: epochs 1–200, patience 1–30, threads 1–8')
    reference=Path(reference).resolve(strict=True)
    reference_data=Path(reference_data).resolve(strict=True)
    files=[reference,reference_data/'report.json']+[reference_data/(s+'.jsonl') for s in ('train','validation','test')]
    if not all(p.is_file() for p in files):
        raise ValueError('Provide the trusted reference checkpoint and exact reference training dataset')
    with job_lock(data):
        job=data/'jobs'/name
        job.mkdir(parents=True,exist_ok=False)
        refhash={str(p):file_hash(p) for p in files}
        record=dict(name=name,state='running',stage='snapshot',started=int(time.time()),reference_sha256=refhash[str(reference)])
        def update(**values):
            record.update(values)
            core.write_json(job/'job.json',record)
        update()
        try:
            inventory=copy_archives(sources(data,'human'),job/'archives')
            if not inventory:
                raise ValueError('No human archives available')
            core.write_json(job/'reference.json',refhash)
            update(stage='dataset',archives=len(inventory))
            core.write_json(job/'snapshot.json',inventory)
            command('dataset.py',job/'archives',job/'dataset',log=job/'training.log')
            update(stage='prepare')
            command('prepare_training.py',job/'dataset',reference_data,job/'balanced',log=job/'training.log')
            update(stage='train')
            model=data/'models'/name
            command('candidate.py',job/'balanced',reference,model,'--epochs',epochs,'--patience',patience,
                    '--device',device,'--threads',threads,log=job/'training.log')
            if any(file_hash(p)!=sha for p,sha in refhash.items()):
                raise ValueError('Reference inputs changed during job; candidate not eligible for managed release')
            update(stage='review',state='complete',comparison=core.read_json(model/'comparison.json'),finished=int(time.time()))
        except BaseException as exc:
            update(state='failed',error=str(exc),finished=int(time.time()))
            raise
        return record


def release(data,name):
    label(name)
    with job_lock(data):
        record=core.read_json(data/'jobs'/name/'job.json')
        if record['state']!='complete':
            raise ValueError('Only completed jobs can be packaged')
        path=data/'releases'/(name+'.zip')
        command('release_candidate.py',data/'models'/name,path,log=data/'jobs'/name/'training.log')
        manifest,_=core.policy_package(path)
        return dict(path=str(path),policy_id=manifest['policy_id'],status='ready_for_manual_trial')


def summary(data):
    jobs=[]
    for p in sorted((data/'jobs').glob('*/job.json'),key=lambda p:p.stat().st_mtime,reverse=True)[:30]:
        r=core.read_json(p)
        comparison=r.get('comparison',{})
        jobs.append({k:r.get(k) for k in ('name','state','stage','started','finished','error')} |
                    {'comparison':{k:comparison.get(k) for k in ('reference_loss','candidate_loss','wins','groups','recommended_for_live_trial')}})
    return dict(legacy={c:len(archive_paths(data/'legacy'/c)) for c in cohorts(data)},
                jobs=jobs,releases=sorted(p.stem for p in (data/'releases').glob('*.zip')),
                transactions=[{k:r.get(k) for k in ('id','action','status','detail')} for r in
                              sorted((core.read_json(p) for p in (data/'backups').glob('*/transaction.json')),
                                     key=lambda r:r['created_ns'],reverse=True)[:30]])


def analytics_interpreter():
    """Use the actual Windows Python executable, not the venv redirector.

    The dashboard is stdlib-only. Terminating a venv redirector on Windows
    can leave its child alive with open snapshot and log handles.
    Frozen onedir builds must continue dispatching through their own executable.
    """
    if sys.platform=='win32' and not getattr(sys,'frozen',False):
        base=getattr(sys,'_base_executable',None)
        if not base or not Path(base).is_file():
            raise ValueError('Cannot locate base Python for Windows dashboard')
        return base
    return sys.executable


@contextmanager
def analytics_command(data, cfg, minimaps, port, selected=None):
    """Run existing analytics with a frozen merged view; originals untouched."""
    learned=[c for c in cohorts(data) if c.startswith('learned-')]
    if selected:
        if len(selected)!=len(set(selected)) or not set(selected)<=set(learned) or len(selected)>4:
            raise ValueError('Choose up to four distinct available learned cohorts')
        learned=selected
    elif len(learned)>4:
        raise ValueError('Select up to four learned cohorts using --cohort')
    with tempfile.TemporaryDirectory(dir=data) as tmp:
        root=Path(tmp)
        for c in ['human','baseline']+learned:
            copy_archives(sources(data,c),root/c/'archives')
        if not learned:
            learned=['learned-empty']
            (root/learned[0]/'archives').mkdir(parents=True)
        def short(c):
            return c if len(c)<=64 else c[:51]+'-'+core.digest(c.encode())[:12]
        args=['--human',root/'human','--before',root/'baseline','--after',root/learned[0],
              '--after-label',short(learned[0]),'--port',port]
        for c in learned[1:]:
            args+=['--learned-cohort',f'{short(c)}={root/c}']
        if minimaps:
            args+=['--minimaps',Path(minimaps).resolve()]
        try:
            args+=['--log',collector.log_path(cfg)]
        except ValueError:
            pass
        yield [analytics_interpreter(),str(TOOLS/'dashboard/server.py'),*map(str,args)]


def analytics(data,cfg,minimaps,port,selected=None):
    with analytics_command(data,cfg,minimaps,port,selected) as command:
        print('Analytics uses a frozen archive snapshot. Restart to refresh archive data.',flush=True)
        subprocess.run(command,cwd=ROOT,check=True)
