"""Headless integration clients. No shell evaluation or direct public network connections."""
import http.client
import io
import tempfile
import time
from contextlib import ExitStack
from . import core, collector, lifecycle
import json
from pathlib import Path
import subprocess
import sys

from .agent import ACTIONS, LIMITS, TOKEN, SNAPSHOT_LIMIT

ROOT=Path(__file__).resolve().parents[1]


class LocalClient:
    def __init__(self,data):
        if not str(data).strip():
            raise ValueError('Select a private manager workspace directory')
        self.data=Path(data).expanduser().resolve()

    def run(self,*args):
        cmd=[sys.executable,'-m','manager','--data',str(self.data),*map(str,args)]
        done=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
        if done.returncode:
            raise ValueError((done.stderr or done.stdout or 'Manager operation failed')[-4000:])
        try:
            return json.loads(done.stdout)
        except ValueError:
            return done.stdout.strip()

    def overview(self):
        return dict(status=self.run('status'),history=self.run('history'),maintenance=None)

    def action(self,action,*,package=None,influence=10,preset=None,telemetry=False,transaction=None,confirmed=False):
        if not confirmed or action not in ACTIONS:
            raise ValueError('Confirm the game is stopped')
        args=[action,'--game-stopped']
        if action in ('install','deploy'):
            args.append(str(Path(package).resolve(strict=True)))
            if action=='deploy':
                args.extend(['--influence',str(influence)])
        elif action=='configure':
            if preset:
                args.extend(['--preset',preset])
            if telemetry:
                args.append('--enable-telemetry')
        else:
            args.append(transaction)
        return self.run(*args)


class RemoteClient:
    def __init__(self,port,token):
        self.port=int(port)
        self.token=token.strip()
        if not 1024<=self.port<=65535 or not TOKEN.fullmatch(self.token):
            raise ValueError('Enter a forwarded port (1024–65535) and valid agent token')

    def request(self,method,endpoint,body=None,headers=None):
        # Direct loopback connection, never follows redirects or uses proxy environment.
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=180 if method=='POST' else 10)
        try:
            conn.request(method,'/api/v1/'+endpoint,body=body,
                         headers={'Authorization':'Bearer '+self.token,**(headers or {})})
            response=conn.getresponse()
            raw=response.read(4*1024**2+1)
            if len(raw)>4*1024**2:
                raise ValueError('Agent response too large')
            result=json.loads(raw)
            if response.status!=200:
                raise ValueError(str(result.get('error','Agent request rejected')))
            return result
        except (OSError,http.client.HTTPException,ValueError) as exc:
            if method=='POST':
                raise ValueError(f'{exc}. Do not retry blindly; check remote history first.') from None
            raise
        finally:
            conn.close()

    def overview(self):
        result=self.request('GET','status')
        if result.get('agent_version')!=1:
            raise ValueError('Unsupported agent version')
        result['history']=self.request('GET','history')
        return result

    def action(self,action,*,package=None,influence=10,preset=None,telemetry=False,transaction=None,confirmed=False):
        if not confirmed or action not in ACTIONS:
            raise ValueError('Confirm the remote game is stopped')
        headers={'X-Game-Stopped':'yes'}
        if action in ('install','deploy'):
            with Path(package).open('rb') as f:
                body=f.read(LIMITS[action]+1)
            if not 0<len(body)<=LIMITS[action]:
                raise ValueError('Package size exceeds agent limit')
            headers['Content-Type']='application/zip'
            if action=='deploy':
                headers['X-Influence']=str(influence)
        else:
            body=json.dumps({'preset':preset,'enable_telemetry':telemetry} if action=='configure'
                            else {'transaction':transaction}).encode()
            headers['Content-Type']='application/json'
        return self.request('POST',action,body,headers)

    def download_human(self,destination):
        destination=Path(destination).resolve()
        if destination.exists():
            raise ValueError('Choose a new destination folder')
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=120)
        try:
            conn.request('GET','/api/v1/human-snapshot',headers={'Authorization':'Bearer '+self.token})
            response=conn.getresponse()
            raw=response.read(SNAPSHOT_LIMIT+1)
            if response.status!=200:
                raise ValueError('Agent could not produce snapshot; check archive count and size')
            if len(raw)>SNAPSHOT_LIMIT:
                raise ValueError('Snapshot exceeds transport budget')
        finally:
            conn.close()
        contents=core.zip_contents(io.BytesIO(raw),SNAPSHOT_LIMIT)
        manifest=json.loads(contents.pop('snapshot.json'))
        if manifest.get('format')!=1 or manifest.get('cohort')!='human' or set(contents)!=set(manifest['sha256']):
            raise ValueError('Invalid snapshot manifest')
        if not contents:
            raise ValueError('Empty snapshot')
        for name,value in contents.items():
            if not collector.ARCHIVE.fullmatch(name) or core.digest(value)!=manifest['sha256'][name]:
                raise ValueError('Invalid archive identity or hash')
        with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
            stage=Path(tmp)/'snapshot'
            stage.mkdir(mode=0o700)
            for name,value in contents.items():
                core.atomic(stage/name,value)
            if destination.exists():
                raise ValueError('Destination appeared during transfer')
            stage.rename(destination)
        return dict(archives=len(contents),destination=str(destination))


class AnalyticsSession:
    """Own a single local dashboard child and its snapshot for private evaluation."""
    def __init__(self,data,minimaps=None,port=8765,selected=None):
        self.stack=ExitStack()
        self.process=None
        self.url=f'http://127.0.0.1:{port}'
        try:
            cfg=core.settings(data)
            command=self.stack.enter_context(lifecycle.analytics_command(data,cfg,minimaps,port,selected))
            temp=self.stack.enter_context(tempfile.TemporaryDirectory(dir=data))
            path=Path(temp)/'dashboard.log'
            with path.open('w',encoding='utf-8') as log:
                self.process=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            end=time.monotonic()+15
            while time.monotonic()<end:
                output=path.read_text(encoding='utf-8',errors='replace')
                if self.process.poll() is not None:
                    raise ValueError(output[-2000:] or 'Dashboard process exited')
                if 'Bot Warfare Dashboard: '+self.url in output:
                    return
                time.sleep(.1)
            raise ValueError('Dashboard did not start within 15 seconds')
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.stack.close()
