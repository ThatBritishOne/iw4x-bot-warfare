"""Authenticated loopback management agent. Use an SSH tunnel for remote access."""
import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import re
import secrets
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from zipfile import BadZipFile, ZipFile, ZIP_STORED

from . import core, lifecycle, collector

ACTIONS = ('install','deploy','configure','rollback')
LIMITS = {'install':64*1024**2, 'deploy':4*1024**2, 'configure':4096, 'rollback':4096}
SNAPSHOT_LIMIT = 32*1024**2
TOKEN = re.compile(r'[A-Za-z0-9_-]{43}\Z')


def arm(data, action, seconds=300):
    if action not in ACTIONS or not 30 <= seconds <= 600:
        raise ValueError('Authorisation must be for one known action and last 30–600 seconds')
    record = dict(action=action, expires=int(time.time())+seconds, nonce=secrets.token_hex(16))
    core.write_json(core.safe_path(data,'agent-arm.json'),record)
    return record


def disarm(data):
    core.safe_path(data,'agent-arm.json').unlink(missing_ok=True)


def permission(data):
    path=core.safe_path(data,'agent-arm.json')
    if not path.exists():
        return None
    record=core.read_json(path)
    if record['action'] not in ACTIONS or record['expires']<=time.time():
        return None
    return record


def token_for(data, monitor=False):
    path=core.safe_path(data,'monitor-token' if monitor else 'agent-token')
    if not path.exists():
        core.atomic(path,(secrets.token_urlsafe(32)+'\n').encode())
    token=path.read_text().strip()
    if not TOKEN.fullmatch(token):
        raise ValueError('Invalid agent token')
    return token


def audit(data,action,outcome,**extra):
    path=core.safe_path(data,'agent-audit.jsonl')
    if path.exists() and path.stat().st_size>1024**2:
        os.replace(path,core.safe_path(data,'agent-audit.previous.jsonl'))
    record=dict(at=int(time.time()),action=action,outcome=outcome,**extra)
    with path.open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(record,separators=(',',':'))+'\n')


def options(action, body, influence):
    if action in ('install','deploy'):
        if not body or len(body)>LIMITS[action]:
            raise ValueError('Invalid package size')
        if action=='deploy':
            if not re.fullmatch(r'0|[1-9][0-9]?',influence or '') or int(influence)>50:
                raise ValueError('Influence must be 0–50')
            return {'package':io.BytesIO(body),'influence':int(influence)}
        return {'package':io.BytesIO(body)}
    values=json.loads(body)
    if not isinstance(values,dict):
        raise ValueError('Expected JSON object')
    if action=='configure':
        if set(values)!={'preset','enable_telemetry'} or values['preset'] not in (None,'compatibility','human-like','performance') or type(values['enable_telemetry']) is not bool:
            raise ValueError('Invalid preset or telemetry setting')
        if values['preset'] is None and not values['enable_telemetry']:
            raise ValueError('Choose settings')
        return dict(preset_name=values['preset'],enable_telemetry=values['enable_telemetry'])
    if set(values)!={'transaction'} or not isinstance(values['transaction'],str) or not re.fullmatch(r'[0-9a-f]{32}',values['transaction']):
        raise ValueError('Invalid transaction')
    return values


def human_snapshot(data):
    """Bounded, authenticated transfer of existing human archives only."""
    inventory={}
    output=io.BytesIO()
    total=0
    with ZipFile(output,'w',ZIP_STORED) as z:
        for path in lifecycle.sources(data,'human'):
            if len(inventory)>=4000 or not collector.ARCHIVE.fullmatch(path.name):
                raise ValueError('Too many archives')
            if path.is_symlink() or path.stat().st_size>SNAPSHOT_LIMIT-total:
                raise ValueError('Snapshot exceeds budget')
            with path.open('rb') as stream:
                raw=stream.read(SNAPSHOT_LIMIT-total+1)
            if len(raw)>SNAPSHOT_LIMIT-total:
                raise ValueError('Snapshot exceeds budget')
            sha=core.digest(raw)
            if path.name in inventory:
                if inventory[path.name]!=sha:
                    raise ValueError('Conflicting archive identity')
                continue
            inventory[path.name]=sha
            z.writestr(path.name,raw)
            total+=len(raw)
        if not inventory:
            raise ValueError('No human archives')
        z.writestr('snapshot.json',json.dumps(dict(format=1,cohort='human',sha256=inventory)))
    if output.tell()>SNAPSHOT_LIMIT:
        raise ValueError('Snapshot exceeds transport budget')
    return output.getvalue()


def create_server(data,cfg,port=8767):
    # Import here so python -m manager can call this module without a circular import.
    from .__main__ import status,lock,apply_game_action
    if not cfg['game']:
        raise ValueError('Register a game first')
    game=Path(cfg['game'])
    token=token_for(data)
    monitor_token=token_for(data,monitor=True)

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(10)

        def reply(self,code,obj):
            raw=json.dumps(obj,allow_nan=False).encode()
            self.send_body(code,raw,'application/json')

        def send_body(self,code,raw,mime):
            self.send_response(code)
            self.send_header('Content-Type',mime)
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            try:
                self.wfile.write(raw)
            except (BrokenPipeError,ConnectionResetError):
                pass

        def authorised(self):
            # SSH local/remote port numbers can differ. No public hostnames, CORS, or browser origins.
            if not re.fullmatch(r'(?:127\.0\.0\.1|localhost):[0-9]{1,5}',self.headers.get('Host','')) or self.headers.get('Origin'):
                self.reply(403,{'error':'loopback host required'})
                return False
            credential=self.headers.get('Authorization','').encode()
            expected=monitor_token if self.command=='GET' and self.path=='/api/v1/monitor' else token
            if not hmac.compare_digest(credential,('Bearer '+expected).encode()):
                self.reply(401,{'error':'unauthorised'})
                return False
            return True

        def do_GET(self):
            if not self.authorised():
                return
            try:
                if self.path=='/api/v1/monitor':
                    s=status(data,cfg)
                    self.reply(200,dict(format=1,**{k:s.get(k) for k in ('runtime_present','observed_policy','log_age_seconds','totals','cohorts')}))
                elif self.path=='/api/v1/status':
                    self.reply(200,dict(status=status(data,cfg),maintenance=permission(data),agent_version=1))
                elif self.path=='/api/v1/human-snapshot':
                    with lock(data):
                        raw=human_snapshot(data)
                    self.send_body(200,raw,'application/zip')
                elif self.path=='/api/v1/history':
                    self.reply(200,lifecycle.summary(data))
                else:
                    self.reply(404,{'error':'unknown endpoint'})
            except (OSError,ValueError,KeyError,TypeError):
                self.reply(503,{'error':'manager state unavailable'})

        def do_POST(self):
            if not self.authorised():
                return
            action=self.path.removeprefix('/api/v1/')
            if self.path!='/api/v1/'+action or action not in ACTIONS:
                self.reply(404,{'error':'unknown endpoint'})
                return
            try:
                length=self.headers.get('Content-Length','')
                if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1 or not re.fullmatch(r'[0-9]{1,9}',length) or not 0<int(length)<=LIMITS[action]:
                    self.reply(413,{'error':'invalid body size'})
                    return
                grant=permission(data)
                if grant is None or grant['action']!=action:
                    self.reply(403,{'error':'local maintenance authorisation required'})
                    return
                if self.headers.get('X-Game-Stopped')!='yes':
                    self.reply(400,{'error':'confirm game stopped'})
                    return
                size=int(length)
                # Bound total read time too, rather than permit indefinite slow uploads.
                start=time.monotonic()
                raw=bytearray()
                while len(raw)<size:
                    if time.monotonic()-start>60:
                        raise ValueError('Upload deadline exceeded')
                    chunk=self.rfile.read1(min(65536,size-len(raw)))
                    if not chunk:
                        raise ValueError('Incomplete request')
                    raw.extend(chunk)
                params=options(action,bytes(raw),self.headers.get('X-Influence'))
                with lock(data):
                    current=permission(data)
                    if current is None or current!=grant:
                        self.reply(403,{'error':'maintenance authorisation expired'})
                        return
                    # Consume before action. Even a failed transaction needs a new local authorisation.
                    audit(data,action,'attempt',body_sha256=hashlib.sha256(raw).hexdigest())
                    disarm(data)
                    try:
                        result=apply_game_action(data,game,action,**params)
                    except Exception:
                        audit(data,action,'failed')
                        raise
                    audit(data,action,'applied',transaction=result.get('transaction',result.get('id')))
                self.reply(200,result)
            except (ValueError,KeyError,TypeError,OSError,BadZipFile,RuntimeError,NotImplementedError) as exc:
                # No server paths, stack traces or secrets in API error responses.
                self.reply(400,{'error':'operation rejected or interrupted; check local agent audit and transaction history'})
            except Exception:
                self.reply(500,{'error':'operation failed; inspect local transaction history'})

        def log_message(self,*args):
            pass

    return HTTPServer(('127.0.0.1',port),Handler)


def serve(data,cfg,port):
    if not 1024<=port<=65535:
        raise ValueError('Agent port must be 1024–65535')
    if hasattr(os,'geteuid') and os.geteuid()==0:
        raise ValueError('Run agent under the game account, not root')
    with create_server(data,cfg,port) as http:
        print(f'Agent listening on 127.0.0.1:{http.server_port}. Use SSH forwarding. Token: {data/"agent-token"}',flush=True)
        http.serve_forever()
