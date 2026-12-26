"""Local browser manager. No public listener, cookies, CORS or remote shell."""
import hmac
import json
import os
import secrets
import string
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import core, fleet
from .client import LocalClient, RemoteClient, AnalyticsSession

STATIC = Path(__file__).resolve().parent / 'static'
ROOT = Path(__file__).resolve().parents[1]
ASSETS = {'/': ('desktop.html', 'text/html'), '/desktop.css': ('desktop.css', 'text/css'),
          '/desktop.js': ('desktop.js', 'application/javascript')}


def action_allowed(scope, kind):
    return scope == 'always' or scope == 'connected' and kind != 'none' or scope == 'game' and kind in ('game','remote') or scope == 'local' and kind in ('game','offline') or scope == 'offline' and kind == 'offline' or scope == 'localgame' and kind == 'game' or scope == 'remote' and kind == 'remote'


def field(args, name):
    value = args.get(name)
    if not isinstance(value, str) or not value.strip() or len(value) > 4096 or '\x00' in value:
        raise ValueError('Choose a valid '+name.replace('_',' ')+'.')
    return value.strip()


def integer(args, name, low, high, default):
    value = args.get(name, default)
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be between {low} and {high}')
    return value


def approved(args, name):
    if args.get(name) is not True:
        raise ValueError('Explicit confirmation is required: '+name.replace('_',' '))


class Manager:
    def __init__(self, data):
        self.data = Path(data)
        self.kind = 'none'
        self.client = None
        self.overview = None
        self.analytics = None
        self.schedule = None
        self.servers = []
        self.active = None
        self.last = None
        self.lock = threading.RLock()
        self.worker = None
        self.closed = False
        if (self.data/'manager.json').is_file():
            self.start('open', {'workspace': str(self.data)})

    def snapshot(self):
        with self.lock:
            return dict(kind=self.kind, workspace=str(self.data), target=str(self.client.data) if isinstance(self.client,LocalClient) else 'Remote agent' if self.client else None,
                        overview=self.overview, analytics=self.analytics.url if self.analytics else None,
                        schedule=self.schedule, servers=self.servers, active=self.active, last=self.last)

    def start(self, action, args):
        with self.lock:
            if self.closed or self.active:
                raise ValueError('Wait for the current operation to finish.')
            scopes = {'open':'always','register':'always','offline':'always','remote':'always','disconnect':'connected','refresh':'connected',
                      'install':'game','deploy':'game','configure':'game','rollback':'game','import':'local','collect':'localgame',
                      'train':'offline','release':'local','schedule_configure':'offline','schedule_status':'offline','schedule_tick':'offline',
                      'schedule_disable':'offline','scheduler_install':'offline','scheduler_remove':'offline',
                      'analytics_start':'local','analytics_stop':'always','download':'remote','fleet':'always'}
            if action not in scopes or not action_allowed(scopes[action], self.kind):
                raise ValueError('This action is unavailable in the current workspace.')
            self.active = action
            self.last = None
            def run():
                try:
                    result = self.perform(action,args)
                    last = dict(action=action,ok=True,result=result)
                except Exception as exc:
                    last = dict(action=action,ok=False,error=str(exc))
                with self.lock:
                    self.last = last
                    self.active = None
            self.worker = threading.Thread(target=run, name='manager-operation')
            self.worker.start()

    def refresh(self):
        result = self.client.overview()
        # No maintenance grant details in the browser, only the authorised action.
        grant = result.get('maintenance')
        if grant: result['maintenance'] = {'action':grant.get('action')}
        self.overview = result
        return 'Workspace refreshed'

    def set_client(self, client, kind):
        result = client.overview()
        grant = result.get('maintenance')
        if grant: result['maintenance'] = {'action': grant.get('action')}
        with self.lock:
            self.client, self.kind, self.overview = client, kind, result
            self.schedule = None
            if isinstance(client,LocalClient): self.data = client.data
        return 'Workspace connected'

    def perform(self, action, args):
        if action in ('open','register','offline','remote','disconnect') and self.analytics:
            raise ValueError('Stop analytics before switching workspaces.')
        if action in ('open','register','offline'):
            client = LocalClient(field(args,'workspace'))
            if action != 'open':
                if (client.data/'manager.json').exists():
                    raise ValueError('Workspace already exists. Open it instead.')
                client.run('setup','--offline-workspace') if action == 'offline' else client.run('setup','--game',field(args,'game'))
            cfg = core.settings(client.data)
            return self.set_client(client, 'game' if cfg['game'] else 'offline')
        if action == 'remote':
            client = RemoteClient(integer(args,'port',1024,65535,8767),field(args,'token'))
            return self.set_client(client,'remote')
        if action == 'disconnect':
            with self.lock:
                self.client = self.overview = self.schedule = None
                self.kind = 'none'
            return 'Disconnected'
        if action == 'refresh': return self.refresh()
        if action == 'fleet':
            self.servers = fleet.status(field(args,'path'))['servers']
            return 'Server status updated'
        client = self.client
        if action in ('install','deploy','configure','rollback'):
            approved(args,'game_stopped')
            params = {}
            if action in ('install','deploy'):
                params['package'] = field(args,'package')
                if action == 'deploy': params['influence'] = integer(args,'influence',0,50,10)
            elif action == 'configure':
                params['preset'] = field(args,'preset')
                if params['preset'] not in ('compatibility','human-like','performance'): raise ValueError('Unknown preset')
                params['telemetry'] = args.get('telemetry') is True
                if params['telemetry']: approved(args,'players_informed')
            else: params['transaction'] = field(args,'transaction')
            result = client.action(action,confirmed=True,**params)
            try: self.refresh()
            except Exception as exc: return {'operation':result,'warning':'Change completed; refresh failed: '+str(exc)}
            return result
        if action == 'analytics_start':
            if self.analytics: raise ValueError('Stop the existing analytics session first.')
            names = args.get('cohorts') or None
            if names is not None and (not isinstance(names,list) or len(names)>4 or not all(isinstance(n,str) for n in names)):
                raise ValueError('Choose up to four learned cohorts.')
            maps = args.get('maps') or None
            self.analytics = AnalyticsSession(client.data,maps,integer(args,'port',1024,65535,8765),names)
            return 'Analytics started'
        if action == 'analytics_stop':
            if self.analytics:
                self.analytics.close()
                self.analytics = None
            return 'Analytics stopped'
        if action == 'download':
            approved(args,'private_destination')
            return client.download_human(Path(field(args,'path'))/('human-snapshot-'+str(time.time_ns())))
        if action == 'import':
            approved(args,'frozen')
            cmd = ('import-legacy',field(args,'path'),field(args,'cohort'),'--frozen')
        elif action == 'collect':
            approved(args,'exclusive_collector')
            cmd = ('collect',)
        elif action == 'train':
            approved(args,'offline')
            cmd = ('train',field(args,'name'),'--reference',field(args,'reference'),'--reference-data',field(args,'dataset'),'--offline','--device','auto')
        elif action == 'release':
            cmd = ('release',field(args,'name'))
        elif action == 'schedule_configure':
            approved(args,'offline')
            cmd = ('schedule','configure','--reference',field(args,'reference'),'--reference-data',field(args,'dataset'),
                   '--hours',integer(args,'hours',1,168,24),'--minimum',integer(args,'minimum',1,10000,10),'--offline')
        elif action in ('schedule_status','schedule_tick','schedule_disable'):
            cmd = ('schedule',action.split('_')[1])
        elif action in ('scheduler_install','scheduler_remove'):
            verb = action.split('_')[1]
            if os.name == 'nt':
                cmdline = ['powershell.exe','-NoProfile','-File',str(ROOT/'installers/schedule-windows.ps1'),'-Workspace',str(client.data),'-Python',sys.executable]
                if verb == 'remove': cmdline.append('-Remove')
                result = subprocess.run(cmdline,capture_output=True,text=True,errors='replace')
                if result.returncode: raise ValueError((result.stderr or result.stdout)[-4000:])
                return result.stdout[-4000:]
            if not sys.platform.startswith('linux'): raise ValueError('Scheduler registration requires Windows or Linux systemd.')
            cmd = ('schedule','timer',verb)
        else: raise ValueError('Unknown operation')
        result = client.run(*cmd)
        if action.startswith('schedule_'): self.schedule = client.run('schedule','status')
        self.refresh()
        return result

    def browse(self, args):
        # Only authenticated local UI may list names; never returns file contents.
        kind = args.get('kind','directory')
        if kind not in ('directory','zip','pt','json'): raise ValueError('Unknown picker type')
        raw = args.get('path') or str(Path.home())
        if raw == '@drives' and os.name == 'nt':
            return dict(path='@drives',parent=None,entries=[dict(name=c+':',path=c+':\\',directory=True) for c in string.ascii_uppercase if Path(c+':\\').is_dir()])
        p = Path(raw).expanduser().resolve(strict=True)
        if not p.is_dir(): p = p.parent
        entries = []
        for item in p.iterdir():
            try:
                is_dir = item.is_dir()
                if is_dir or kind != 'directory' and item.is_file() and item.suffix.lower()=='.'+kind:
                    entries.append(dict(name=item.name,path=str(item),directory=is_dir))
                if len(entries)>=1000: break
            except OSError: continue
        parent = str(p.parent) if p.parent!=p else '@drives' if os.name=='nt' else None
        return dict(path=str(p),parent=parent,entries=sorted(entries,key=lambda e:(not e['directory'],e['name'].casefold())))

    def close(self):
        with self.lock: self.closed = True
        if self.worker and self.worker.is_alive(): self.worker.join()
        if self.analytics: self.analytics.close()


def server(data, port=0):
    state = Manager(data)
    token = secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self,status,body,content='application/json'):
            if content=='application/json': body=json.dumps(body,default=str).encode()
            self.send_response(status)
            self.send_header('Content-Type',content+'; charset=utf-8')
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(body)
        def valid_host(self):
            host=f'127.0.0.1:{self.server.server_port}'
            return self.headers.get('Host')==host and self.headers.get('Origin') in (None,'http://'+host)
        def authorised(self):
            return hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+token).encode())
        def do_GET(self):
            if not self.valid_host(): return self.send(403,{'error':'Local host only'})
            if self.path in ASSETS:
                name,mime=ASSETS[self.path]
                return self.send(200,(STATIC/name).read_bytes(),mime)
            if not self.authorised(): return self.send(401,{'error':'Launch the manager to connect to this session.'})
            if self.path=='/api/desktop/state': return self.send(200,state.snapshot())
            return self.send(404,{'error':'Not found'})
        def do_POST(self):
            if not self.valid_host() or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}':
                return self.send(403,{'error':'Local origin required'})
            if not self.authorised(): return self.send(401,{'error':'Not authorised'})
            try:
                if self.headers.get_content_type()!='application/json': raise ValueError('JSON required')
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=16384: raise ValueError('Invalid request length')
                body=json.loads(self.rfile.read(n))
                if not isinstance(body,dict): raise ValueError('Object required')
                if self.path=='/api/desktop/browse': return self.send(200,state.browse(body))
                if self.path=='/api/desktop/action':
                    if not isinstance(body.get('args',{}),dict): raise ValueError('Invalid arguments')
                    state.start(body.get('action'),body.get('args',{}))
                    return self.send(202,{'accepted':True})
                if self.path=='/api/desktop/stop':
                    with state.lock:
                        if state.active: raise ValueError('Wait for the operation to finish.')
                        state.closed=True
                    self.send(200,{'stopped':True})
                    threading.Thread(target=self.server.shutdown,daemon=True).start()
                    return
                self.send(404,{'error':'Not found'})
            except (ValueError,OSError,TypeError,KeyError) as exc: self.send(400,{'error':str(exc)})
    http=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    return http,state,token


def launch(data):
    http,state,token=server(data)
    url=f'http://127.0.0.1:{http.server_port}/#'+token
    print('Bot Warfare Manager is running locally. Use Exit manager or Ctrl+C to stop.',flush=True)
    print(url,flush=True)
    try:
        try: webbrowser.open(url)
        except webbrowser.Error: print('Open the local URL above in your browser.',flush=True)
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        http.server_close()
        state.close()
