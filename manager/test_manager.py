"""Integration tests against real release format and synthetic logs."""
import csv
import gzip
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import urllib.request
import urllib.error
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from manager import core, collector
from manager.__main__ import preset, status, main, status_server
from tools.release.package import build

HUMAN='BWTELEMETRY|3|start|mp_terminal|war\n'
SAMPLE='3|sample|1000|1|0|0|0|0|0|0|stand|smg|0|1|0|1|100|0|0|0|ump45_mp'
CONTEXT='BWCONTEXT|1|mp_terminal|war|1000|1|1|12|3|0|1|150|crouch|90\n'


def learned(ident='v4-12345678', influence=10, mapname='mp_terminal'):
    return (f'BWPOLICY|load|id={ident}|map={mapname}|mode=war|influence={influence}|global=9|mode_rows=8|map_rows=5\n'
            +f'BWLEARNED|3|start|{mapname}|war\n'+'BWLEARNED|'+SAMPLE+'|2|5\n')


class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.game=self.root/'game'
        (self.game/'userraw').mkdir(parents=True)
        self.data=self.root/'private'
        self.cfg=core.setup(self.data,self.game,history=True)
        self.cfg['min_free_mib']=1
        self.log=self.game/'userraw/console_mp.log'

    def tearDown(self):
        self.temp.cleanup()

    def policy(self, bad=False, override=False):
        path=self.root/'policy.zip'
        profile=b'BWPOLICY1,1\nall,10,20,30,40,50\n'
        release=dict(policy_id='v4-12345678',checkpoint_sha256='12345678'+'0'*56,
                     experimental_override=override,comparison={'recommended_for_live_trial':True},
                     profile_sha256={'all_all_policy.csv':core.digest(profile) if not bad else 'bad'})
        with ZipFile(path,'w') as z:
            z.writestr('release.json',json.dumps(release))
            z.writestr('suggested.cfg','ignored')
            z.writestr('learned/all_all_policy.csv',profile)
        return path

    def archives(self,cohort):
        return sorted((self.data/'telemetry'/cohort/'archives').glob('*.csv.gz'))

    def test_install_real_runtime_preserves_waypoint_and_cfg(self):
        z=self.root/'runtime.zip'
        build(z)
        cfg=self.game/'userraw/server.cfg'
        cfg.write_text('set unrelated 1')
        waypoints=self.game/'userraw/scriptdata/waypoints'
        waypoints.mkdir(parents=True)
        custom=waypoints/'mp_terminal_wp.csv'
        custom.write_text('custom')
        result=core.transaction(self.data,self.game,core.runtime_package(z,self.game),'install')
        self.assertTrue((self.game/'userraw/maps/mp/bots/_bot.gsc').is_file())
        self.assertEqual(custom.read_text(),'custom')
        self.assertEqual(cfg.read_text(),'set unrelated 1')
        core.restore(self.data,self.game,self.data/'backups'/result['transaction'])
        self.assertFalse((self.game/'userraw/maps/mp/bots/_bot.gsc').exists())
        self.assertEqual(custom.read_text(),'custom')

    def test_deploy_and_restore_preserves_other_files(self):
        directory=self.game/'userraw/scriptdata/learned'
        directory.mkdir(parents=True)
        old=directory/'mp_terminal_war_policy.csv'
        old.write_text('old')
        other=directory/'routes.csv'
        other.write_text('routes')
        cfg=self.game/'userraw/botwarfare.cfg'
        original=b'// preserve me\r\nset bots_policy_id "v3-old"\r\nset bots_main_chat "0"\r\n'
        cfg.write_bytes(original)
        result=core.deploy(self.data,self.game,self.policy())
        self.assertIn('v4-12345678-r',cfg.read_text())
        self.assertIn('set bots_main_chat "0"',cfg.read_text())
        self.assertFalse(old.exists())
        new=directory/'all_all_policy.csv'
        self.assertTrue(new.exists())
        self.assertEqual(other.read_text(),'routes')
        core.restore(self.data,self.game,self.data/'backups'/result['transaction'])
        self.assertEqual(cfg.read_bytes(),original)
        self.assertEqual(old.read_text(),'old')
        self.assertFalse(new.exists())

    def test_hash_and_override_rejected(self):
        with self.assertRaises(ValueError):
            core.policy_package(self.policy(bad=True))
        with self.assertRaises(ValueError):
            core.policy_package(self.policy(override=True))

    def test_zip_traversal(self):
        z=self.root/'bad.zip'
        with ZipFile(z,'w') as f:
            f.writestr('../escape','bad')
        with self.assertRaises(ValueError):
            core.zip_contents(z,4096)

    def test_rollback_refuses_intervening_edit(self):
        result=core.deploy(self.data,self.game,self.policy())
        cfg=self.game/'userraw/botwarfare.cfg'
        cfg.write_text('local edits')
        with self.assertRaises(ValueError):
            core.restore(self.data,self.game,self.data/'backups'/result['transaction'])
        self.assertEqual(cfg.read_text(),'local edits')

    def test_rollback_requires_reverse_order(self):
        a=core.deploy(self.data,self.game,self.policy())
        b=preset(self.data,self.game,'human-like',False)
        with self.assertRaises(ValueError):
            core.restore(self.data,self.game,self.data/'backups'/a['transaction'])
        core.restore(self.data,self.game,self.data/'backups'/b['transaction'])
        core.restore(self.data,self.game,self.data/'backups'/a['transaction'])

    def test_transaction_failure_reverts(self):
        a=self.game/'userraw/a.cfg'
        b=self.game/'userraw/b.cfg'
        a.write_text('old')
        real=core.atomic
        def fail(path,value,*args,**kwargs):
            if path==b and value==b'new':
                raise OSError('injected failure')
            return real(path,value,*args,**kwargs)
        with patch.object(core,'atomic',side_effect=fail), self.assertRaises(OSError):
            core.transaction(self.data,self.game,{'userraw/a.cfg':b'new','userraw/b.cfg':b'new'},'test')
        self.assertEqual(a.read_text(),'old')
        self.assertFalse(b.exists())

    def test_collect_four_streams_version_change_and_idempotence(self):
        self.log.write_text(HUMAN+'BWTELEMETRY|'+SAMPLE+'\n'+CONTEXT+
                           'BWBASELINE|3|start|mp_terminal|war\nBWBASELINE|'+SAMPLE+'|2|5\n'+learned())
        result=collector.collect(self.data,self.cfg)
        self.assertEqual(result['accepted'],4)
        for name in ('human','context','baseline','learned-v4-12345678-i10'):
            self.assertEqual(len(self.archives(name)),1)
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],0)
        with self.log.open('a') as f:
            f.write(learned('v5-12345678')+learned('v5-12345678',20))
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],2)
        self.assertEqual(len(self.archives('learned-v5-12345678-i10')),1)
        self.assertEqual(len(self.archives('learned-v5-12345678-i20')),1)

    def test_no_stale_policy_reuse(self):
        self.log.write_text(learned()+ 'BWLEARNED|3|start|mp_terminal|war\nBWLEARNED|'+SAMPLE+'|2|5\n')
        r=collector.collect(self.data,self.cfg)
        self.assertEqual(r['accepted'],1)
        self.assertEqual(r['unattributed'],1)

    def test_default_adoption_skips_history_and_carries_context(self):
        self.cfg['history']=False
        self.log.write_text(learned())
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],0)
        with self.log.open('a') as f:
            f.write(learned())
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],1)
        with self.log.open('a') as f:
            f.write('BWLEARNED|'+SAMPLE.replace('1000','2000')+'|2|5\n')
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],1)
        rows=[]
        for file in self.archives('learned-v4-12345678-i10'):
            with gzip.open(file,'rt') as f:
                rows.extend(csv.DictReader(f))
        self.assertEqual(len({r['segment'] for r in rows}),1)

    def test_source_move_and_rotation(self):
        self.log.write_text(learned())
        collector.collect(self.data,self.cfg)
        new=self.game/'userraw/logs/console_mp.log'
        new.parent.mkdir()
        self.log.rename(new)
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],0)
        new.rename(new.with_suffix('.old'))
        new.write_text(learned())
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],1)
        self.assertEqual(len(self.archives('learned-v4-12345678-i10')),2)

    def test_path_switch_preserves_partial_or_complete_previous_records(self):
        self.log.write_text(learned())
        collector.collect(self.data,self.cfg)
        with self.log.open('a') as f:
            f.write('BWLEARNED|'+SAMPLE+'|2|5\nincomplete')
        new=self.game/'userraw/logs/console_mp.log'
        new.parent.mkdir()
        new.write_text(learned('v5-12345678'))
        os.utime(new,(self.log.stat().st_mtime+1,self.log.stat().st_mtime+1))
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],1)
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],1)
        self.assertEqual(len(self.archives('learned-v5-12345678-i10')),1)

    def test_retry_after_partial_publication(self):
        self.log.write_text(HUMAN+'BWTELEMETRY|'+SAMPLE+'\n'+learned())
        real=collector.atomic
        def fail(path,value):
            if 'learned-' in str(path):
                raise OSError('injected failure')
            return real(path,value)
        with patch.object(collector,'atomic',side_effect=fail),self.assertRaises(OSError):
            collector.collect(self.data,self.cfg)
        self.assertEqual(len(self.archives('human')),1)
        self.assertEqual(collector.collect(self.data,self.cfg)['accepted'],2)
        self.assertEqual(len(self.archives('human')),1)
        self.assertEqual(len(self.archives('learned-v4-12345678-i10')),1)

    def test_console_prefix_and_chat_not_parsed(self):
        self.log.write_text('Jordan: '+learned().splitlines()[0]+'\n'+'BWLEARNED|3|start|mp_terminal|war\nBWLEARNED|'+SAMPLE+'|2|5\n'+''.join('[    120] '+line+'\n' for line in learned().splitlines()))
        r=collector.collect(self.data,self.cfg)
        self.assertEqual(r['accepted'],1)
        self.assertEqual(r['unattributed'],1)

    def test_local_status_api_auth(self):
        with status_server(self.data,self.cfg,0) as server:
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try:
                url=f'http://127.0.0.1:{server.server_port}/api/v1/status'
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with self.assertRaises(urllib.error.HTTPError) as err:
                    opener.open(url,timeout=3)
                self.assertEqual(err.exception.code,401)
                token=(self.data/'api-token').read_text().strip()
                request=urllib.request.Request(url,headers={'Authorization':'Bearer '+token})
                with opener.open(request,timeout=3) as response:
                    self.assertEqual(json.load(response)['api_version'],1)
            finally:
                server.shutdown()
                worker.join()

    def test_game_stop_confirmation_and_status(self):
        with self.assertRaises(SystemExit):
            main(['--data',str(self.data),'deploy',str(self.policy())])
        self.assertFalse(status(self.data,self.cfg)['runtime_present'])

if __name__=='__main__':
    unittest.main()
