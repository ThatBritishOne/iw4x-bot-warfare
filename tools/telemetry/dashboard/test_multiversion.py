import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from test_dashboard import write
from server import Dashboard, cohort_settings, named_path, optional_data
from diagnostics import performance, latest_policy, summarise, tail
try:
    from policy_report import report as policy_report
except ImportError:
    policy_report = None


class MultiVersionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.args = SimpleNamespace(human=self.root/'human', before=self.root/'base',
                                    after=self.root/'v2', after_label='V2',
                                    learned_cohort=[('V3',self.root/'v3')],
                                    interval=60,max_archives=100,minimaps=None,
                                    log=None,model_dir=None,candidate_dir=None)
    def test_separate_versions_and_empty_v3(self):
        for path,cohort,gen in [(self.args.human,'human',100),
                                (self.args.before,'baseline',200),
                                (self.args.after,'learned',300)]:
            for seg in (1,2):
                write(path/'archives',seg,[(t*1000,t*10,1) for t in range(20)],
                      cohort=cohort,generation=gen,segment=seg)
        d=Dashboard(self.args);d.refresh()
        key=('mp_test','war')
        self.assertEqual(d.overview['learned_cohorts'],['learned','V3'])
        self.assertEqual(d.overview['cohort_labels']['learned'],'V2')
        self.assertEqual(d.maps[key]['cohorts']['learned']['samples'],40)
        self.assertIsNone(d.maps[key]['cohorts']['V3'])
        self.assertIsNone(d.maps[key]['scores']['V3']['coverage'])
        for seg in (1,2):
            # Same CSV cohort field ("learned"), different archive generation.
            write(self.root/'v3'/'archives',seg,[(t*1000,200+t*10,1) for t in range(25)],
                  cohort='learned',generation=400,segment=seg)
        write(self.root/'v3'/'archives',3,[(0,0,1)],cohort='baseline',generation=400,segment=3)
        d.refresh();d.refresh()
        self.assertEqual(d.maps[key]['cohorts']['learned']['samples'],40)
        self.assertEqual(d.maps[key]['cohorts']['V3']['samples'],50)
        self.assertEqual(d.overview['cohorts']['V3']['excluded'],1)
        self.assertEqual(d.maps[key]['scores']['learned']['coverage'],100)
        self.assertLess(d.maps[key]['scores']['V3']['coverage'],100)
        self.assertEqual(d.overview['maps'][0]['scores'],d.maps[key]['scores'])
        self.assertNotEqual(d.maps[key]['cohorts']['V3']['replay'],d.maps[key]['cohorts']['learned']['replay'])

    def test_duplicate_sources(self):
        self.args.learned_cohort=[('V3',self.args.after)]
        with self.assertRaises(ValueError):
            cohort_settings(self.args)
        self.args.learned_cohort=[('V2',self.root/'v3')]
        with self.assertRaises(ValueError):
            cohort_settings(self.args)

    def test_duplicate_archive_names(self):
        for path in (self.args.after,self.root/'v3'):
            write(path/'archives',0,[(0,0,1)],cohort='learned',generation=300)
        d=Dashboard(self.args)
        with self.assertRaisesRegex(ValueError,'Duplicate archive identities'):
            d.refresh()

    def test_named_path(self):
        self.assertEqual(named_path('V3=C:/path/with spaces'),('V3',Path('C:/path/with spaces')))
        for bad in ('V3', '=somewhere', 'V3=', '../V3=one'):
            with self.assertRaises(Exception):
                named_path(bad)

    def test_optional_candidate_training_history(self):
        for name,selection in (('v2','legacy'),('v3','equal_group_loss')):
            root=self.root/name
            root.mkdir()
            (root/'metrics.json').write_text(json.dumps(dict(
                validation_history=[.08,.07], validation={'loss':.07},
                test={'loss':.08},validation_selection=selection)))
        self.args.model_dir=self.root/'v2'
        self.args.candidate_dir=self.root/'v3'
        data=optional_data(self.args)
        self.assertEqual([r['label'] for r in data['model_histories']],['v2','v3'])
        self.assertEqual(data['model_histories'][1]['selection'],'Equal-group validation loss')

    def test_recent_performance(self):
        lines=['[ 100] BWPERF|astar|calls=278|empty=0|nodes=5107|max_nodes=118',
               'BWPERF|astar|calls=22|empty=1|nodes=93|max_nodes=12',
               'BWPERF|tactical|allowed=9|dropped=0',
               'BWPERF|tactical|allowed=3|dropped=2',
               'BWPERF|astar|calls=1|empty=2|nodes=10|max_nodes=10',
               'BWPERF|events|allowed=5|dropped=0',
               'BWDIAG|STALL|count=1', 'script runtime error']
        p=performance(lines)
        self.assertEqual(p['astar']['calls_per_report'],150)
        self.assertAlmostEqual(p['astar']['nodes_per_call'],5200/300)
        self.assertEqual(p['astar']['peak_nodes'],118)
        self.assertEqual(p['tactical']['dropped'],2)
        self.assertEqual((p['rejected'],p['stalls'],p['script_error_markers']),(1,1,1))
        self.assertIsNone(performance([])['astar']['nodes_per_call'])

    @unittest.skipIf(policy_report is None,'policy_report dependency not available')
    def test_latest_policy_and_cache(self):
        old='BWPOLICY|load|id=v2|map=mp_test|mode=war|influence=10|global=9|mode_rows=8|map_rows=5'
        new=old.replace('id=v2','id=v3')
        log=self.root/'console.log'
        log.write_text(old+'\n'+new+'\n'+'BWPERF|tactical|allowed=6|dropped=0\n')
        self.assertEqual(latest_policy(tail(log),policy_report)['id'],'v3')
        self.args.log=log
        cache={}
        a=optional_data(self.args,cache)
        self.assertEqual(a['live_policy']['id'],'v3')
        self.assertEqual(a['performance']['Live']['policy_ids'],['v2','v3'])
        self.assertEqual(a['performance']['Live']['tactical']['allowed'],6)
        self.assertIn('Live',cache)
        with log.open('a') as f:
            f.write('BWPERF|tactical|allowed=3|dropped=1\n')
        b=optional_data(self.args,cache)
        self.assertEqual(b['performance']['Live']['tactical']['allowed'],9)
        self.assertNotIn(str(log),json.dumps(b))

if __name__=='__main__':
    unittest.main()
