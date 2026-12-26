import json
from pathlib import Path, PurePosixPath
import tempfile
import unittest
from unittest.mock import patch
from manager import core, schedule, fleet, timer, agent
from manager.client import RemoteClient
from manager import test_agent


class SchedulingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.data=self.root/'offline'
        core.setup(self.data,None)
        self.ref=self.root/'model.pt';self.ref.write_bytes(b'reference')
        self.reference=self.root/'dataset';self.reference.mkdir()
        for name in ('report.json','train.jsonl','validation.jsonl','test.jsonl'):
            (self.reference/name).write_text('{}')
        self.archives=self.data/'legacy/human/archives';self.archives.mkdir(parents=True)
        self.name='123-0-'+('a'*20)+'.csv.gz'
        (self.archives/self.name).write_bytes(b'archive')

    def tearDown(self):self.tmp.cleanup()

    def configure(self):
        schedule.configuration(self.data,self.ref,self.reference,hours=1,minimum=1)

    def test_due_and_new_data(self):
        self.configure()
        def train(data,name,*args):
            job=data/'jobs'/name;job.mkdir(parents=True)
            core.write_json(job/'snapshot.json',{self.name:'sha'})
            return {'comparison':{'recommended_for_live_trial':True}}
        with patch('manager.lifecycle.train',side_effect=train) as run:
            r=schedule.tick(self.data,100000)
            self.assertEqual(r['status'],'review')
            self.assertEqual(schedule.tick(self.data,100001)['status'],'not_due')
            self.assertEqual(schedule.tick(self.data,104000)['status'],'insufficient_new_archives')
            self.assertEqual(run.call_count,1)
            self.assertFalse((self.data/'releases').exists())
            schedule.disable(self.data)
            self.assertEqual(schedule.tick(self.data,108000)['status'],'disabled')

    def test_reference_change_fails_closed(self):
        self.configure();self.ref.write_bytes(b'modified')
        with patch('manager.lifecycle.train') as run:
            with self.assertRaises(ValueError):schedule.tick(self.data,100000)
            run.assert_not_called()

    def test_failure_backoff_and_retry(self):
        self.configure()
        with patch('manager.lifecycle.train',side_effect=ValueError('insufficient data')):
            with self.assertRaises(ValueError):schedule.tick(self.data,100000)
            self.assertEqual(schedule.view(self.data)['last']['status'],'failed')
            self.assertEqual(schedule.tick(self.data,100001)['status'],'not_due')
        self.assertFalse((self.data/'.schedule.lock').exists())

    def test_online_workspace_refused(self):
        game=self.root/'game';(game/'userraw').mkdir(parents=True)
        other=self.root/'live';core.setup(other,game)
        with self.assertRaises(ValueError):schedule.configuration(other,self.ref,self.reference)

    def test_lock_and_timer(self):
        self.configure();(self.data/'.schedule.lock').mkdir()
        self.assertEqual(schedule.tick(self.data)['status'],'busy')
        with patch('manager.timer.ROOT',PurePosixPath('/opt/bot-warfare')), patch('manager.timer.sys.executable','/usr/bin/python3'):
            files=timer.units(PurePosixPath('/home/game/manager'))
        self.assertEqual(len(files),2)
        self.assertIn('schedule',next(v for k,v in files.items() if k.endswith('.service')))
        self.assertIn('OnCalendar=*:0/15',next(v for k,v in files.items() if k.endswith('.timer')))

    def test_fleet_local_and_unavailable(self):
        f=self.root/'fleet.json'
        def entry(name,workspace):return {'name':name,'kind':'local','workspace':str(workspace)}
        core.write_json(f,{'format':1,'servers':[entry('local',self.data),entry('missing',self.root/'missing')]})
        results=fleet.status(f)['servers']
        self.assertTrue(results[0]['available'])
        self.assertFalse(results[1]['available'])
        self.assertNotIn('console_log',results[0])
        core.write_json(f,{'format':1,'servers':[entry('local',self.data),entry('dup',self.data)]})
        with self.assertRaises(ValueError):fleet.load(f)


# Reuse the HTTP fixture without repeating the earlier inherited tests.
class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.fixture=test_agent.AgentTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

    def test_monitor_scope(self):
        f=self.fixture
        token=agent.token_for(f.data,monitor=True)
        self.assertNotEqual(token,f.token)
        client=RemoteClient(f.server.server_port,token)
        result=client.request('GET','monitor')
        self.assertEqual(result['format'],1)
        self.assertNotIn('console_log',result)
        self.assertNotIn('maintenance',result)
        agent.arm(f.data,'configure')
        for method,path in [('GET','status'),('GET','history'),('GET','human-snapshot'),('POST','configure')]:
            with self.assertRaises(ValueError):client.request(method,path)
        self.assertIsNotNone(agent.permission(f.data))
        with self.assertRaises(ValueError):f.client.request('GET','monitor')

    def test_fleet_remote(self):
        f=self.fixture
        cfg=f.root/'fleet.json'
        core.write_json(cfg,{'format':1,'servers':[{'name':'BM3','kind':'agent','port':f.server.server_port,'token_file':str(f.data/'monitor-token')}]})
        result=fleet.status(cfg)
        self.assertTrue(result['servers'][0]['available'])
        self.assertNotIn('token',str(result))


if __name__=='__main__':unittest.main()
