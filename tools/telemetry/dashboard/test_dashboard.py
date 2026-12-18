import csv
import gzip
import json
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

from store import CohortIndex, compare
from server import Dashboard, asset, handler_for

FIELDS = ('segment','map','gametype','time_ms','connection_id','x','y','z','vx','vy','vz','stance',
          'weapon_class','recent_fire','life','ads_percent','yaw_cd','cohort')


def write(root, offset, rows, cohort='human', generation=100, segment=1):
    root.mkdir(parents=True,exist_ok=True)
    path = root/f'{generation}-{offset}-{"a"*20}.csv.gz'
    with gzip.open(path,'wt',newline='') as f:
        w=csv.writer(f);w.writerow(FIELDS)
        for t,x,life in rows:
            w.writerow([segment,'mp_test','war',t,1,x,0,0,40,0,0,'stand','rifle',0,life,0,0,cohort])
    return path


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def test_incremental_and_retention(self):
        d=self.root/'archives'
        a=write(d,0,[(0,0,1),(250,10,1)])
        ix=CohortIndex(self.root,'human',100)
        ix.scan(); self.assertEqual(ix.buckets['mp_test','war'].ms,250)
        write(d,20,[(500,20,1),(750,30,1)])
        ix.scan(); self.assertEqual(ix.buckets['mp_test','war'].ms,750)
        ix.scan(); self.assertEqual(ix.status()['samples'],4)
        a.unlink();ix.scan()
        self.assertEqual(ix.buckets['mp_test','war'].ms,250)
        self.assertEqual(ix.status()['samples'],2)
    def test_gap_life_generation_and_cohort(self):
        d=self.root/'archives'
        write(d,0,[(0,0,1),(1000,10,2),(2000,20,2),(5000,30,2)])
        write(d,20,[(6000,40,2)],cohort='learned')
        write(d,30,[(6000,40,2)],generation=101)
        ix=CohortIndex(self.root,'human',100);ix.scan()
        self.assertEqual(ix.status()['excluded'],1)
        self.assertEqual(ix.buckets['mp_test','war'].ms,1000)
    def test_corrupt_archive(self):
        d=self.root/'archives'
        p=write(d,0,[(0,0,1),(1000,10,1)])
        p.write_bytes(p.read_bytes()[:-5])
        ix=CohortIndex(self.root,'human',100);ix.scan()
        self.assertEqual(ix.status()['samples'],0)
        self.assertEqual(ix.status()['unreadable'],1)
    def test_bounded_window(self):
        d=self.root/'archives'
        for i in range(7):write(d,i,[(i*1000,i,1)])
        ix=CohortIndex(self.root,'human',5);ix.scan()
        self.assertEqual(ix.status()['archives'],4)
        write(d,8,[(8000,8,1)]);ix.scan()
        self.assertEqual(ix.status()['archives'],5)
        write(d,9,[(9000,9,1)]);ix.scan()
        self.assertEqual(ix.status()['archives'],4)
        self.assertTrue(ix.status()['truncated'])
    def test_similarity_requires_groups(self):
        h=self.root/'h'/'archives'; b=self.root/'b'/'archives'
        for d,c in ((h,'human'),(b,'baseline')):
            for seg in (1,2):
                write(d,seg,[(i*1000,i,1) for i in range(25)],cohort=c,segment=seg)
        ix=CohortIndex(h,'human',100); bx=CohortIndex(b,'baseline',100)
        ix.scan();bx.scan()
        self.assertEqual(compare(ix.buckets['mp_test','war'],bx.buckets['mp_test','war'])['coverage'],100)
        self.assertIsNone(compare(ix.buckets['mp_test','war'],None)['coverage'])
    def test_asset_validation(self):
        config=self.root/'mp_test.json'
        (self.root/'local.png').write_bytes(b'image')
        obj=dict(image='local.png',width=512,height=512,world_to_pixel=[1,0,0,0,-1,512],validated=False)
        config.write_text(json.dumps(obj))
        self.assertIsNotNone(asset(self.root,'mp_test'))
        obj['image']='../outside.png';config.write_text(json.dumps(obj))
        self.assertIsNone(asset(self.root,'mp_test'))
        self.assertIsNone(asset(self.root,'../mp_test'))
    def test_after_appears_without_restarting(self):
        args=SimpleNamespace(human=self.root/'h',before=self.root/'b',after=self.root/'a',
                             interval=60,max_archives=100,minimaps=None,log=None,model_dir=None)
        write(args.human/'archives',0,[(0,0,1),(1000,10,1)])
        write(args.before/'archives',0,[(0,0,1),(1000,10,1)],cohort='baseline')
        d=Dashboard(args);d.refresh()
        self.assertIsNone(d.maps['mp_test','war']['cohorts']['learned'])
        write(args.after/'archives',0,[(0,0,1),(1000,10,1)],cohort='learned')
        d.refresh()
        self.assertEqual(d.maps['mp_test','war']['cohorts']['learned']['transitions'],1)
        self.assertEqual(d.overview['cohorts']['learned']['samples'],2)
        d.refresh()
        self.assertEqual(d.overview['cohorts']['learned']['samples'],2)

    def test_http(self):
        args=SimpleNamespace(human=self.root/'h',before=self.root/'b',after=self.root/'a',
                             interval=60,max_archives=100,minimaps=None,log=None,model_dir=None)
        write(args.human/'archives',0,[(0,0,1),(1000,10,1)])
        d=Dashboard(args);d.refresh()
        with ThreadingHTTPServer(('127.0.0.1',0),handler_for(d)) as http:
            t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
            url=f'http://127.0.0.1:{http.server_address[1]}'
            try:
                with urlopen(url+'/api/overview') as r:
                    self.assertEqual(json.load(r)['cohorts']['human']['samples'],2)
                with urlopen(url+'/api/map?map=mp_test&mode=war') as r:
                    self.assertEqual(json.load(r)['cohorts']['human']['transitions'],1)
                with urlopen(url+'/') as r:self.assertIn(b'Bot Warfare',r.read())
                with self.assertRaises(HTTPError) as e:urlopen(Request(url+'/',headers={'Host':'evil.invalid'}))
                self.assertEqual(e.exception.code,403)
                with self.assertRaises(HTTPError) as e:urlopen(url+'/../server.py')
                self.assertEqual(e.exception.code,404)
            finally:
                http.shutdown();t.join()


if __name__=='__main__':
    unittest.main()
