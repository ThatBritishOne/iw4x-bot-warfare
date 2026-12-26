import http.client
import json
from pathlib import Path, PurePosixPath
import tempfile
import threading
import time
import unittest
from zipfile import ZipFile
from unittest.mock import patch

from manager import agent, core, collector
from manager.client import LocalClient, RemoteClient
from manager.test_manager import HUMAN, SAMPLE
from tools.release.package import build


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.game=self.root/'game'
        (self.game/'userraw').mkdir(parents=True)
        self.data=self.root/'manager'
        self.cfg=core.setup(self.data,self.game,history=True)
        self.cfg['min_free_mib']=1
        self.server=agent.create_server(self.data,self.cfg,0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.token=agent.token_for(self.data)
        self.client=RemoteClient(self.server.server_port,self.token)

    def tearDown(self):
        self.server.shutdown()
        self.thread.join(timeout=3)
        self.server.server_close()
        self.tmp.cleanup()

    def raw(self,method,path,headers=None,body=None):
        conn=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        try:
            conn.request(method,path,body=body,headers=headers or {})
            r=conn.getresponse()
            return r.status,r.read()
        finally:
            conn.close()

    def auth(self,**headers):
        return {'Authorization':'Bearer '+self.token,**headers}

    def policy(self):
        path=self.root/'policy.zip'
        profile=b'BWPOLICY1,1\nall,10,20,30,40,50\n'
        with ZipFile(path,'w') as z:
            z.writestr('release.json',json.dumps(dict(policy_id='v5-12345678',checkpoint_sha256='12345678'+'0'*56,
                experimental_override=False,comparison={'recommended_for_live_trial':True},profile_sha256={'all_all_policy.csv':core.digest(profile)})))
            z.writestr('suggested.cfg','ignored')
            z.writestr('learned/all_all_policy.csv',profile)
        return path

    def test_loopback_and_auth(self):
        self.assertEqual(self.server.server_address[0],'127.0.0.1')
        self.assertEqual(self.raw('GET','/api/v1/status')[0],401)
        self.assertEqual(self.raw('GET','/api/v1/status',self.auth(Host='example.com'))[0],403)
        self.assertEqual(self.raw('GET','/api/v1/status',self.auth(Origin='https://example.com'))[0],403)
        self.assertIsNone(self.client.overview()['maintenance'])
        self.assertEqual(self.raw('POST','/api/v1/shell',self.auth(),b'x')[0],404)

    def test_install_and_rollback_one_shot(self):
        package=self.root/'runtime.zip'
        build(package)
        with self.assertRaises(ValueError):
            self.client.action('install',package=package,confirmed=True)
        agent.arm(self.data,'install')
        with self.assertRaises(ValueError):
            self.client.action('install',package=package)
        result=self.client.action('install',package=package,confirmed=True)
        self.assertTrue(self.client.overview()['status']['runtime_present'])
        self.assertIsNone(agent.permission(self.data))
        with self.assertRaises(ValueError):
            self.client.action('install',package=package,confirmed=True)
        agent.arm(self.data,'rollback')
        self.client.action('rollback',transaction=result['transaction'],confirmed=True)
        self.assertFalse(self.client.overview()['status']['runtime_present'])

    def test_deploy_and_configure(self):
        agent.arm(self.data,'deploy')
        result=self.client.action('deploy',package=self.policy(),influence=20,confirmed=True)
        self.assertEqual(result['detail']['influence'],20)
        cfg=self.game/'userraw/botwarfare.cfg'
        self.assertIn('bots_learned_policy_influence "20"',cfg.read_text())
        agent.arm(self.data,'configure')
        self.client.action('configure',preset='human-like',telemetry=True,confirmed=True)
        self.assertIn('bots_telemetry "1"',cfg.read_text())

    def test_bad_package_consumes_grant(self):
        path=self.root/'invalid.zip';path.write_bytes(b'not zip')
        agent.arm(self.data,'install')
        with self.assertRaises(ValueError):
            self.client.action('install',package=path,confirmed=True)
        self.assertIsNone(agent.permission(self.data))
        self.assertEqual(list((self.data/'backups').glob('*')),[])
        records=[json.loads(x) for x in (self.data/'agent-audit.jsonl').read_text().splitlines()]
        self.assertEqual([r['outcome'] for r in records],['attempt','failed'])

    def test_expired_or_wrong_grant(self):
        agent.arm(self.data,'rollback')
        with self.assertRaises(ValueError):
            self.client.action('configure',preset='human-like',confirmed=True)
        core.write_json(self.data/'agent-arm.json',{'action':'configure','expires':int(time.time())-1})
        with self.assertRaises(ValueError):
            self.client.action('configure',preset='human-like',confirmed=True)
        agent.disarm(self.data)

    def test_snapshot_only_human_and_no_overwrite(self):
        (self.game/'userraw/console_mp.log').write_text(HUMAN+'BWTELEMETRY|'+SAMPLE+'\n')
        collector.collect(self.data,self.cfg)
        dest=self.root/'download'
        self.assertEqual(self.raw('GET','/api/v1/human-snapshot')[0],401)
        result=self.client.download_human(dest)
        self.assertEqual(result['archives'],1)
        original=next((self.data/'telemetry/human/archives').glob('*.gz'))
        self.assertEqual((dest/original.name).read_bytes(),original.read_bytes())
        with self.assertRaises(ValueError):
            self.client.download_human(dest)

    def test_local_headless_client(self):
        client=LocalClient(self.data)
        self.assertFalse(client.overview()['status']['runtime_present'])
        with self.assertRaises(ValueError):
            client.action('configure',preset='human-like')
        result=client.action('configure',preset='human-like',confirmed=True)
        self.assertEqual(result['action'],'configure')
        self.assertEqual(client.overview()['history']['transactions'][0]['id'],result['transaction'])

    @patch('manager.service.ROOT',PurePosixPath('/opt/bot-warfare'))
    @patch('manager.service.sys.executable','/usr/bin/python3')
    def test_agent_service_unit_distinct(self):
        from manager.service import unit
        data=PurePosixPath('/home/agent/manager')
        old,old_body=unit(data,'agent')
        new,new_body=unit(data,'agent',True,8768)
        self.assertNotEqual(old,new)
        self.assertIn('"run"',old_body)
        self.assertIn('"agent" "--port" "8768"',new_body)
        self.assertIn('User=agent',new_body)

    def test_analytics_subprocess_lifetime(self):
        import socket
        from manager.client import AnalyticsSession
        with socket.socket() as s:
            s.bind(('127.0.0.1',0))
            port=s.getsockname()[1]
        original=set(self.data.iterdir())
        session=AnalyticsSession(self.data,port=port)
        try:
            conn=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
            try:
                conn.request('GET','/')
                r=conn.getresponse()
                self.assertEqual(r.status,200)
                self.assertIn(b'Bot Warfare',r.read())
            finally:conn.close()
        finally:session.close()
        self.assertIsNotNone(session.process.poll())
        self.assertEqual(set(self.data.iterdir()),original)
        session.close()
