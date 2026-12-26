"""Bot Warfare Manager: optional standard-library CLI and local status API."""
import argparse
from contextlib import contextmanager
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sys
import subprocess
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import core, collector, lifecycle, service

ROOT=Path(__file__).resolve().parents[1]


@contextmanager
def lock(data):
    p=data/'.manager.lock'
    try:
        p.mkdir()
    except FileExistsError:
        raise ValueError('Manager busy (or stale lock); verify no manager process is running before removing lock')
    try:
        yield
    finally:
        p.rmdir()


def status(data,cfg):
    path=data/'collector.json'
    state=core.read_json(path) if path.exists() else {}
    try:
        source=collector.log_path(cfg,state.get('active'))
        age=max(0,round(time.time()-source.stat().st_mtime))
    except (OSError,ValueError):
        source=None
        age=None
    cohorts={}
    for p in (data/'telemetry').glob('*/archives'):
        files=[f for f in p.glob('*.csv.gz') if collector.ARCHIVE.fullmatch(f.name) and f.is_file()]
        cohorts[p.parent.name]=dict(archives=len(files),bytes=sum(f.stat().st_size for f in files))
    game=Path(cfg['game']) if cfg['game'] else None
    installed=bool(game and core.safe_path(game,'userraw/maps/mp/bots/_bot.gsc').is_file())
    return dict(api_version=1,runtime_present=installed,console_log=str(source) if source else None,
                observed_policy=state.get('sources',{}).get(state.get('active'),{}).get('observed_policy'),
                log_age_seconds=age,collection=state.get('last'),totals=state.get('totals',{}),cohorts=cohorts)


def status_server(data,cfg,port):
    token_path=data/'api-token'
    if not token_path.exists():
        core.atomic(token_path,(secrets.token_urlsafe(32)+'\n').encode())
    token=token_path.read_text().strip()
    if len(token)<32:
        raise ValueError('Invalid API token')
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(5)
            super().setup()
        def do_GET(self):
            allowed={f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}
            if self.headers.get('Host') not in allowed:
                self.reply(403,{'error':'invalid host'})
                return
            if not hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+token).encode()):
                self.reply(401,{'error':'unauthorized'})
            elif self.path in ('/api/v1/status','/api/v1/history'):
                try:
                    self.reply(200,status(data,cfg) if self.path.endswith('/status') else lifecycle.summary(data))
                except (OSError,ValueError):
                    self.reply(503,{'error':'status unavailable'})
            else:
                self.reply(404,{'error':'not found'})
        def reply(self,code,obj):
            self.send_body(code,json.dumps(obj).encode(),'application/json')
        def send_body(self,code,raw,mime):
            self.send_response(code)
            self.send_header('Content-Type',mime+'; charset=utf-8')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'")
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        def log_message(self,*args):
            pass
    return HTTPServer(('127.0.0.1',port),Handler)


def serve(data,cfg,port):
    with status_server(data,cfg,port) as http:
        print(f'Local read-only API: http://127.0.0.1:{http.server_port}/api/v1/status; token file: {data / "api-token"}',flush=True)
        http.serve_forever()


def preset(data,game,name,enable_telemetry):
    path=core.safe_path(game,'userraw/botwarfare.cfg')
    updates={}
    if name:
        for line in (ROOT/'config'/f'{name}.cfg').read_text().splitlines():
            m=re.fullmatch(r'set (bots_[a-z0-9_]+) "([a-zA-Z0-9_. -]+)"',line.strip())
            if m:
                updates[m[1]]=m[2]
            elif line.strip() and not line.lstrip().startswith('//'):
                raise ValueError('Unexpected preset line')
    if enable_telemetry:
        updates.update(bots_telemetry='1',bots_telemetry_extended='1',bots_telemetry_baseline='1',bots_telemetry_context='1',bots_policy_diag='1')
    if not updates:
        raise ValueError('Choose --preset and/or --enable-telemetry')
    raw=path.read_bytes() if path.exists() else b''
    experiment=core.next_experiment(raw)
    if experiment:
        updates['bots_policy_id']=experiment
    return core.transaction(data,game,{'userraw/botwarfare.cfg':core.merge_config(raw,updates)},'configure',dict(experiment=experiment))


def apply_game_action(data,game,action,package=None,influence=10,preset_name=None,enable_telemetry=False,transaction=None):
    """Caller holds the manager lock and has independently confirmed the game is stopped."""
    if game is None:
        raise ValueError('A game registration is required')
    if action=='install':
        files=core.runtime_package(package,game)
        path=core.safe_path(game,'userraw/botwarfare.cfg')
        if path.exists():
            raw=path.read_bytes()
            experiment=core.next_experiment(raw)
            if experiment:
                files['userraw/botwarfare.cfg']=core.merge_config(raw,{'bots_policy_id':experiment})
        return core.transaction(data,game,files,'install')
    if action=='deploy':
        return core.deploy(data,game,package,influence)
    if action=='configure':
        if preset_name not in (None,'compatibility','human-like','performance'):
            raise ValueError('Unknown configuration preset')
        return preset(data,game,preset_name,enable_telemetry)
    if action=='rollback':
        if not re.fullmatch(r'[0-9a-f]{32}',transaction or ''):
            raise ValueError('Invalid transaction ID')
        return core.restore(data,game,core.safe_path(data,'backups/'+transaction))
    raise ValueError('Unknown game action')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=Path.home()/'.bot-warfare-manager')
    commands=parser.add_subparsers(dest='command',required=True)
    setup=commands.add_parser('setup',help='Register a game directory (does not change game files)')
    target=setup.add_mutually_exclusive_group(required=True)
    target.add_argument('--game',type=Path)
    target.add_argument('--offline-workspace',action='store_true',help='Training and analytics only, no game installation needed')
    setup.add_argument('--log',type=Path,help='Optional custom console log path')
    setup.add_argument('--from-start',action='store_true',help='Import existing logs, only when not already archived elsewhere')
    commands.add_parser('status')
    fleet=commands.add_parser('fleet',help='Read-only overview of configured registrations')
    fleet.add_argument('config',type=Path)
    schedule=commands.add_parser('schedule',help='Configure optional offline candidate scheduling')
    sc=schedule.add_subparsers(dest='schedule_action',required=True)
    configure=sc.add_parser('configure')
    configure.add_argument('--reference',type=Path,required=True)
    configure.add_argument('--reference-data',type=Path,required=True)
    configure.add_argument('--hours',type=int,default=24)
    configure.add_argument('--minimum',type=int,default=10)
    configure.add_argument('--epochs',type=int,default=40)
    configure.add_argument('--patience',type=int,default=6)
    configure.add_argument('--threads',type=int,default=2)
    configure.add_argument('--device',choices=('auto','cpu','cuda'),default='auto')
    configure.add_argument('--offline',action='store_true',required=True)
    for name in ('status','disable','tick'):sc.add_parser(name)
    timer=sc.add_parser('timer')
    timer.add_argument('action',choices=('plan','install','remove','status'))
    agent=commands.add_parser('agent',help='Run the loopback-only remote management agent')
    agent.add_argument('--port',type=int,default=8767)
    arm=commands.add_parser('agent-arm',help='Locally authorise one remote maintenance operation')
    arm.add_argument('action',choices=('install','deploy','configure','rollback'))
    arm.add_argument('--game-stopped',action='store_true',required=True)
    arm.add_argument('--seconds',type=int,default=300)
    commands.add_parser('agent-disarm',help='Revoke an unused remote maintenance authorisation')
    commands.add_parser('history',help='Show jobs, releases, imports and rollback transactions')
    imp=commands.add_parser('import-legacy',help='Copy a frozen historical cohort')
    imp.add_argument('source',type=Path)
    imp.add_argument('cohort')
    imp.add_argument('--frozen',action='store_true',required=True)
    train=commands.add_parser('train',help='Run a complete offline candidate job')
    train.add_argument('name')
    train.add_argument('--reference',type=Path,required=True)
    train.add_argument('--reference-data',type=Path,required=True)
    train.add_argument('--epochs',type=int,default=40)
    train.add_argument('--patience',type=int,default=6)
    train.add_argument('--threads',type=int,default=2)
    train.add_argument('--device',choices=('auto','cpu','cuda'),default='auto')
    train.add_argument('--offline',action='store_true',required=True)
    release=commands.add_parser('release')
    release.add_argument('name')
    svc=commands.add_parser('service')
    svc.add_argument('action',choices=('install','remove','status','plan'))
    svc.add_argument('--legacy-disabled',action='store_true')
    svc.add_argument('--agent',action='store_true',help='Manage separate loopback agent service, not collector')
    svc.add_argument('--agent-port',type=int,default=8767)
    svc.add_argument('--system-user',help='Install system service as this existing non-root account (root required)')
    analytics=commands.add_parser('analytics')
    analytics.add_argument('--minimaps',type=Path)
    analytics.add_argument('--port',type=int,default=8765)
    analytics.add_argument('--cohort',action='append')

    commands.add_parser('collect',help='Collect once from all telemetry streams')
    run=commands.add_parser('run',help='Continuous collector; run as a non-root game service account')
    run.add_argument('--interval',type=int,default=60)
    api=commands.add_parser('serve',help='Read-only localhost status API')
    api.add_argument('--port',type=int,default=8766)
    for name in ('install','deploy','configure','rollback'):
        sub=commands.add_parser(name)
        sub.add_argument('--game-stopped',action='store_true',required=True,help='Confirm the game is stopped; manager cannot verify this')
        if name in ('install','deploy'):
            sub.add_argument('package',type=Path)
        if name=='deploy':
            sub.add_argument('--influence',type=int,default=10)
        if name=='configure':
            sub.add_argument('--preset',choices=('compatibility','human-like','performance'))
            sub.add_argument('--enable-telemetry',action='store_true',help='Confirm players have been informed of opt-in telemetry')
        if name=='rollback':
            sub.add_argument('transaction',help='Transaction ID from install/deploy/configure output')
    args=parser.parse_args(argv)
    data=args.data.resolve()
    if os.name!='nt':
        os.umask(0o077)
    try:
        if args.command=='setup':
            print(json.dumps(core.setup(data,args.game,args.log,args.from_start),indent=2))
            return 0
        if args.command=='fleet':
            from . import fleet
            print(json.dumps(fleet.status(args.config),indent=2));return 0
        cfg=core.settings(data)
        if args.command=='schedule':
            from . import schedule
            if args.schedule_action=='timer':
                from . import timer
                result=timer.manage(data,args.action)
            elif args.schedule_action=='tick':result=schedule.tick(data)
            elif args.schedule_action=='status':result=schedule.view(data)
            else:
                with lock(data):
                    if args.schedule_action=='disable':result=schedule.disable(data)
                    else:result=schedule.configuration(data,args.reference,args.reference_data,args.hours,args.minimum,args.epochs,args.patience,args.threads,args.device)
            print(json.dumps(result,indent=2));return 0
        game=Path(cfg['game']) if cfg['game'] else None
        if game is None and args.command in ('install','deploy','configure','rollback','collect','run','service'):
            raise ValueError('This offline workspace does not manage a game installation')
        if args.command in ('agent','agent-arm','agent-disarm'):
            from . import agent
            if game is None:
                raise ValueError('Agent requires a registered game directory')
            if args.command=='agent':
                agent.serve(data,cfg,args.port)
            elif args.command=='agent-arm':
                with lock(data):
                    print(json.dumps(agent.arm(data,args.action,args.seconds),indent=2))
            else:
                with lock(data):
                    agent.disarm(data)
                    print('Remote maintenance authorisation revoked')
            return 0
        if args.command=='history':
            print(json.dumps(lifecycle.summary(data),indent=2))
            return 0
        if args.command=='train':
            result=lifecycle.train(data,args.name,args.reference,args.reference_data,args.epochs,args.patience,args.device,args.threads,args.offline)
            print(json.dumps(result,indent=2))
            return 0
        if args.command=='release':
            print(json.dumps(lifecycle.release(data,args.name),indent=2))
            return 0
        if args.command=='service':
            if args.action=='plan':
                print(service.unit(data,args.system_user,args.agent,args.agent_port)[1])
            else:
                if args.action=='install' and not args.agent and not args.legacy_disabled:
                    raise ValueError('Disable previous collectors first; confirm with --legacy-disabled')
                print(json.dumps(service.manage(data,args.action,args.system_user,args.agent,args.agent_port),indent=2))
            return 0
        if args.command=='analytics':
            lifecycle.analytics(data,cfg,args.minimaps,args.port,args.cohort)
            return 0
        if args.command=='status':
            print(json.dumps(status(data,cfg),indent=2))
            return 0
        if args.command=='serve':
            if not 1<=args.port<=65535:
                raise ValueError('Invalid API port')
            serve(data,cfg,args.port)
            return 0
        if args.command=='run':
            if not 5<=args.interval<=3600:
                raise ValueError('Interval must be 5–3600 seconds')
            previous=None
            while True:
                try:
                    with lock(data):
                        result=collector.collect(data,cfg)
                    if result!=previous and (result.get('status')!='idle' or previous is None):
                        print(json.dumps(result),flush=True)
                    previous=result
                except (OSError,ValueError) as exc:
                    if str(exc)!=previous:
                        print(f'Collection skipped: {exc}',file=sys.stderr,flush=True)
                    previous=str(exc)
                time.sleep(args.interval)
        with lock(data):
            if args.command=='import-legacy':
                result=lifecycle.import_legacy(data,args.source,args.cohort,args.frozen)
            elif args.command=='collect':
                result=collector.collect(data,cfg)
            else:
                result=apply_game_action(data,game,args.command,
                    package=getattr(args,'package',None),influence=getattr(args,'influence',10),
                    preset_name=getattr(args,'preset',None),enable_telemetry=getattr(args,'enable_telemetry',False),
                    transaction=getattr(args,'transaction',None))
        print(json.dumps(result,indent=2))
        return 0
    except KeyboardInterrupt:
        return 0
    except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as exc:
        print(f'Manager: {exc}',file=sys.stderr)
        return 1


if __name__=='__main__':
    sys.exit(main())
