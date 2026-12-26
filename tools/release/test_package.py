import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from package import build, SCRIPTS
from public_policy import MARKER, PREFIX


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.root=self.base/'root'
        for name in [*SCRIPTS,'scriptdata/waypoints/mp_test_wp.csv',
                     'config/compatibility.cfg','scriptdata/learned/private_policy.csv',
                     'scriptdata/waypoints/private_wp.csv','config/private.cfg',
                     'maps/mp/bots/private.gsc','minimaps/mp_test.png','.env',
                     'userraw/server.cfg','models/model.pt','obsolete-agent.py']:
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
        p=self.root/'tools/release/waypoints.txt';p.parent.mkdir(parents=True);p.write_text('mp_test_wp.csv\n')

    def bundle(self, raw=b'BWPOLICY1,2\nrifle,10,20,30,40,50\nall,1,2,3,4,5\n', name='all_all_policy.csv', extra=False, approve=True):
        p=self.base/'candidate.zip'
        with ZipFile(p,'w') as z:
            z.writestr('learned/'+name,raw)
            z.writestr('release.json',json.dumps({'policy_id':'private-v4-aaaaaaaa',
                'checkpoint_sha256':'a'*64,'experimental_override':not approve,
                'comparison':{'recommended_for_live_trial':approve,'internal_metric':'PRIVATE'},
                'profile_sha256':{name:hashlib.sha256(raw).hexdigest()}}))
            z.writestr('suggested.cfg','secret internal example')
            if extra:z.writestr('private.jsonl','private')
        return p

    def test_runtime_is_deterministic_and_allowlisted(self):
        a=self.base/'dist/a.zip';b=self.base/'b.zip'
        self.assertEqual(build(a,self.root),len(SCRIPTS)+2)
        build(b,self.root)
        self.assertEqual(a.read_bytes(),b.read_bytes())
        with ZipFile(a) as z:
            self.assertIsNone(z.testzip())
            self.assertIn('userraw/scripts/mp/bots.gsc',z.namelist())
            self.assertFalse(any('private' in n or n.endswith('.env') or n.endswith('.pt') for n in z.namelist()))
        with self.assertRaises(FileExistsError):build(a,self.root)
        self.assertEqual(a.read_bytes(),b.read_bytes())

    def test_public_profiles_are_normalised_and_no_internal_metadata(self):
        out=self.base/'public.zip'
        build(out,self.root,self.bundle(),'private-v4-aaaaaaaa','v4-beta1')
        with ZipFile(out) as z:
            self.assertEqual(z.read(MARKER),b'v4-beta1')
            self.assertEqual(z.read(PREFIX+'all_all_policy.csv'),b'BWPOLICY1,2\nall,1,2,3,4,5\nrifle,10,20,30,40,50\n')
            self.assertNotIn('release.json',z.namelist())
            self.assertNotIn('suggested.cfg',z.namelist())
            self.assertNotIn(b'private-v4',z.read('manifest.json'))
            manifest=json.loads(z.read('manifest.json'))
            self.assertEqual(manifest['public_policy'],'v4-beta1')
            self.assertEqual(set(z.namelist())-{'manifest.json'},set(manifest['sha256']))
            self.assertTrue(all(hashlib.sha256(z.read(n)).hexdigest()==digest
                                for n,digest in manifest['sha256'].items()))
            self.assertNotIn(b'secret internal example',z.read('config/prelearned.cfg'))
            self.assertNotIn('bots_telemetry "',z.read('config/prelearned.cfg').decode())


    def test_public_rejects_unknown_classes_and_entries(self):
        for bundle in (lambda:self.bundle(b'BWPOLICY1,1\nJordan,1,2,3,4,5\n'),
                       lambda:self.bundle(name='private_war_policy.csv'),lambda:self.bundle(extra=True),
                       lambda:self.bundle(approve=False),lambda:self.bundle(b'BWPOLICY1,1\nall,1,2,3,4,101\n')):
            with self.subTest(bundle=bundle),self.assertRaises(ValueError):
                build(self.base/'bad.zip',self.root,bundle(),'private-v4-aaaaaaaa','v4-beta1')
        with self.assertRaises(ValueError):
            build(self.base/'bad.zip',self.root,self.bundle(),'wrong','v4')
        self.assertFalse((self.base/'bad.zip').exists())
