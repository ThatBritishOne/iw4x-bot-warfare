import gzip
import tempfile
import threading
import urllib.request
import urllib.error
import unittest
from pathlib import Path, PurePosixPath
from unittest.mock import patch
from subprocess import CalledProcessError
from manager import core, collector, lifecycle, service
from manager.__main__ import status_server, main, status
from manager.test_manager import HUMAN, SAMPLE, learned


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.game=self.root/'game'
        (self.game/'userraw').mkdir(parents=True)
        self.data=self.root/'manager'
        self.cfg=core.setup(self.data,self.game,history=True)
        self.cfg['min_free_mib']=1
        self.log=self.game/'userraw/console_mp.log'
        self.log.write_text(HUMAN+'BWTELEMETRY|'+SAMPLE+'\n'+learned())
        collector.collect(self.data,self.cfg)
        self.human=self.data/'telemetry/human/archives'
        self.bot=self.data/'telemetry/learned-v4-12345678-i10/archives'

    def tearDown(self):
        self.tmp.cleanup()

    def test_import_preserves_identity_and_is_idempotent(self):
        # Existing managed data is deduplicated by original archive name.
        original=next(self.human.glob('*.gz'))
        result=lifecycle.import_legacy(self.data,self.human,'human',True)
        self.assertEqual(result['new_archives'],1)
        self.assertEqual(lifecycle.import_legacy(self.data,self.human,'human',True)['new_archives'],0)
        index=lifecycle.copy_archives(lifecycle.sources(self.data,'human'),self.root/'snapshot')
        self.assertEqual(len(index),1)
        self.assertEqual((self.root/'snapshot'/original.name).read_bytes(),original.read_bytes())
        self.assertTrue(original.exists())

    def test_wrong_cohort_and_duplicate_learned(self):
        with self.assertRaises(ValueError):
            lifecycle.import_legacy(self.data,self.human,'baseline',True)
        with self.assertRaises(ValueError):
            lifecycle.import_legacy(self.data,self.bot,'learned-historical',True)
        with self.assertRaises(ValueError):
            lifecycle.import_legacy(self.data,self.human,'human',False)

    def test_conflicting_file(self):
        original=next(self.human.glob('*.gz'))
        dest=self.root/'snapshot'
        lifecycle.copy_archives([original],dest)
        (dest/original.name).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            lifecycle.copy_archives([original],dest)
        self.assertEqual((dest/original.name).read_bytes(),b'changed')

    def refs(self):
        path=self.root/'reference'
        path.mkdir()
        for f in ['model.pt','report.json','train.jsonl','validation.jsonl','test.jsonl']:
            (path/f).write_text('{}')
        return path/'model.pt',path

    def test_failed_training_is_recorded_and_not_releasable(self):
        model,data=self.refs()
        with patch('manager.lifecycle.command',side_effect=CalledProcessError(1,'dataset')):
            with self.assertRaises(CalledProcessError):
                lifecycle.train(self.data,'v5',model,data,confirmed=True)
        self.assertEqual(lifecycle.summary(self.data)['jobs'][0]['state'],'failed')
        with self.assertRaises(ValueError):
            lifecycle.release(self.data,'v5')
        self.assertFalse((self.data/'.training.lock').exists())

    def test_pipeline_order_and_explicit_release(self):
        model,data=self.refs()
        calls=[]
        def run(script,*args,log):
            calls.append(script)
            if script=='candidate.py':
                dest=args[2]
                dest.mkdir(parents=True)
                core.write_json(dest/'comparison.json',{'recommended_for_live_trial':True})
        with patch('manager.lifecycle.command',side_effect=run):
            result=lifecycle.train(self.data,'v5',model,data,confirmed=True)
        self.assertEqual(calls,['dataset.py','prepare_training.py','candidate.py'])
        self.assertEqual(result['state'],'complete')
        self.assertFalse((self.data/'releases').exists())
        self.assertFalse((self.game/'userraw/botwarfare.cfg').exists())

    @patch('manager.service.ROOT',PurePosixPath('/opt/bot warfare'))
    @patch('manager.service.sys.executable','/usr/bin/python3')
    def test_service_plan_is_scoped_and_escaped(self):
        data=PurePosixPath('/home/game/manager')
        name,body=service.unit(data)
        self.assertIn('bot-warfare-',name)
        self.assertIn(' -m ',body.replace('"',''))
        self.assertIn(' --data ',body.replace('"',''))
        self.assertNotEqual(name,service.unit(PurePosixPath('/home/game/other'))[0])
        self.assertEqual(service.quote('hello %a $b'),'"hello %%a $$b"')
        with self.assertRaises(ValueError):
            service.quote('bad\nvalue')

    def test_windows_analytics_uses_real_interpreter(self):
        base=self.root/'base-python.exe'
        base.touch()
        with patch('manager.lifecycle.sys.platform','win32'), patch('manager.lifecycle.sys._base_executable',str(base),create=True), patch('manager.lifecycle.sys.frozen',False,create=True):
            self.assertEqual(lifecycle.analytics_interpreter(),str(base))
        with patch('manager.lifecycle.sys.platform','win32'), patch('manager.lifecycle.sys.frozen',True,create=True), patch('manager.lifecycle.sys.executable','manager.exe'):
            self.assertEqual(lifecycle.analytics_interpreter(),'manager.exe')

    def test_analytics_selects_existing_cohorts(self):
        with patch('manager.lifecycle.subprocess.run') as run:
            lifecycle.analytics(self.data,self.cfg,None,8765)
            args=run.call_args.args[0]
            self.assertIn('learned-v4-12345678-i10',args)
            self.assertIn('--human',args)
        with self.assertRaises(ValueError):
            lifecycle.analytics(self.data,self.cfg,None,8765,['missing'])

    def test_offline_setup(self):
        root=self.root/'offline'
        self.assertEqual(main(['--data',str(root),'setup','--offline-workspace']),0)
        cfg=core.settings(root)
        self.assertIsNone(cfg['game'])
        self.assertFalse(status(root,cfg)['runtime_present'])
        self.assertEqual(main(['--data',str(root),'collect']),1)

    def test_history_requires_token_and_no_gui_is_served(self):
        with status_server(self.data,self.cfg,0) as server:
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            url=f'http://127.0.0.1:{server.server_port}'
            try:
                with self.assertRaises(urllib.error.HTTPError) as exc:
                    urllib.request.urlopen(url+'/')
                self.assertEqual(exc.exception.code,401)
                with self.assertRaises(urllib.error.HTTPError) as exc:
                    urllib.request.urlopen(url+'/api/v1/history')
                self.assertEqual(exc.exception.code,401)
                token=(self.data/'api-token').read_text().strip()
                for asset in ('/','/app.js','/style.css'):
                    req=urllib.request.Request(url+asset,headers={'Authorization':'Bearer '+token})
                    with self.assertRaises(urllib.error.HTTPError) as exc:
                        urllib.request.urlopen(req)
                    self.assertEqual(exc.exception.code,404)
                req=urllib.request.Request(url+'/api/v1/history',headers={'Authorization':'Bearer '+token})
                with urllib.request.urlopen(req) as r:
                    self.assertIn(b'jobs',r.read())
            finally:
                server.shutdown()
                worker.join()

    @patch('manager.service.ROOT',PurePosixPath('/opt/bot-warfare'))
    @patch('manager.service.sys.executable','/usr/bin/python3')
    def test_system_unit_is_non_root(self):
        data=PurePosixPath('/home/game/manager')
        _,text=service.unit(data,'gameuser')
        self.assertIn('User=gameuser',text)
        self.assertIn('WantedBy=multi-user.target',text)
        with self.assertRaises(ValueError):
            service.unit(data,'root')
