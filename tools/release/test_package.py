import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from package import build, SCRIPTS
from public_policy import MARKER, PREFIX, sha256
from review_policy import review


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.root=self.base/'root'
        self.candidate=self.base/'candidate'
        self.model=b'fixture checkpoint'
        self.checkpoint=sha256(self.model)
        self.parent_id='private-v5-'+self.checkpoint[:8]
        for name in [*SCRIPTS,'scriptdata/waypoints/mp_test_wp.csv',
                     'config/compatibility.cfg','scriptdata/learned/private_policy.csv',
                     'scriptdata/waypoints/private_wp.csv','config/private.cfg',
                     'maps/mp/bots/private.gsc','minimaps/mp_test.png','.env',
                     'userraw/server.cfg','models/model.pt','obsolete-agent.py']:
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
        p=self.root/'tools/release/waypoints.txt';p.parent.mkdir(parents=True);p.write_text('mp_test_wp.csv\n')

    def bundle(self, raw=b'BWPOLICY1,2\nrifle,10,20,30,40,50\nall,1,2,3,4,5\n', name='all_all_policy.csv', extra=False, approve=True, sparse=False):
        profiles={name:raw}
        if sparse:
            profiles.update({'mp_test_war_policy.csv':b'BWPOLICY1,2\nrifle,1,2,3,4,5\nsmg,2,3,4,5,6',
                             'all_war_policy.csv':b'BWPOLICY1,1\nsmg,2,3,4,5,6'})
        p=self.base/'candidate.zip'
        manifest={'checkpoint_sha256':self.checkpoint,'minimum':100,'profiles':{}}
        folder=self.candidate/'profiles'
        folder.mkdir(parents=True,exist_ok=True)
        (self.candidate/'model.pt').write_bytes(self.model)
        hashes={'model.pt':self.checkpoint}
        for n,content in profiles.items():
            (folder/n).write_bytes(content)
            hashes['profiles/'+n]=sha256(content)
            entries={}
            for line in content.decode().splitlines()[1:]:
                c,*values=line.split(',')
                entries[c]={'preferences':list(map(int,values)),
                            'samples':400 if sparse and c=='rifle' and n.startswith('mp_') else 1000,
                            'groups':4 if sparse and n=='all_war_policy.csv' else 10}
            manifest['profiles'][n]=entries
        m=folder/'manifest.json'
        m.write_text(json.dumps(manifest))
        hashes['profiles/manifest.json']=sha256(m.read_bytes())
        (self.candidate/'version.json').write_text(json.dumps({'version':'private-v5','files':hashes}))
        with ZipFile(p,'w') as z:
            for n,content in profiles.items():
                z.writestr('learned/'+n,content)
            z.writestr('release.json',json.dumps({'policy_id':self.parent_id,
                'checkpoint_sha256':self.checkpoint,'experimental_override':not approve,
                'comparison':{'recommended_for_live_trial':approve,'internal_metric':'PRIVATE'},
                'profile_sha256':{n:sha256(content) for n,content in profiles.items()}}))
            z.writestr('suggested.cfg','secret internal example')
            if extra:z.writestr('private.jsonl','private')
        return p

    def reviewed(self, source=None, name='reviewed.zip', **kwargs):
        output=self.base/name
        result=review(self.candidate,source or self.bundle(),output,root=self.root,**kwargs)
        return output,result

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
        bundle,result=self.reviewed()
        build(out,self.root,bundle,result['policy_id'],'v5-beta1')
        with ZipFile(out) as z:
            self.assertEqual(z.read(MARKER),b'v5-beta1')
            self.assertEqual(z.read(PREFIX+'all_all_policy.csv'),b'BWPOLICY1,2\nall,1,2,3,4,5\nrifle,10,20,30,40,50\n')
            for name in ('release.json','review.json','suggested.cfg'):
                self.assertNotIn(name,z.namelist())
            manifest=json.loads(z.read('manifest.json'))
            self.assertEqual(manifest['public_policy'],'v5-beta1')
            self.assertEqual(set(z.namelist())-{'manifest.json'},set(manifest['sha256']))
            self.assertTrue(all(hashlib.sha256(z.read(n)).hexdigest()==digest
                                for n,digest in manifest['sha256'].items()))
            for n in z.namelist():
                self.assertNotIn(b'private-v5',z.read(n))
                self.assertNotIn(b'PRIVATE',z.read(n))
                self.assertNotIn(b'secret internal example',z.read(n))
            self.assertNotIn('bots_telemetry "',z.read('config/prelearned.cfg').decode())

    def test_public_rejects_unreviewed_or_wrong_approval(self):
        source=self.bundle()
        with self.assertRaises(ValueError):
            build(self.base/'bad.zip',self.root,source,self.parent_id,'v5-beta1')
        bundle,result=self.reviewed(source)
        with self.assertRaises(ValueError):
            build(self.base/'bad.zip',self.root,bundle,self.parent_id,'v5-beta1')
        self.assertFalse((self.base/'bad.zip').exists())

    def test_review_rejects_unknown_classes_and_entries(self):
        for bundle in (lambda:self.bundle(b'BWPOLICY1,1\nJordan,1,2,3,4,5\n'),
                       lambda:self.bundle(name='private_war_policy.csv'),lambda:self.bundle(extra=True),
                       lambda:self.bundle(approve=False),lambda:self.bundle(b'BWPOLICY1,1\nall,1,2,3,4,101\n')):
            with self.subTest(bundle=bundle),self.assertRaises(ValueError):
                self.reviewed(bundle())
        self.assertFalse((self.base/'reviewed.zip').exists())

    def test_filter_and_distinct_identity(self):
        source=self.bundle(sparse=True)
        before=source.read_bytes()
        bundle,result=self.reviewed(source)
        self.assertEqual(result['retained_categories'],3)
        self.assertEqual(result['excluded_categories'],2)
        self.assertEqual(result['excluded_files'],['all_war_policy.csv'])
        self.assertNotEqual(result['policy_id'],self.parent_id)
        self.assertEqual(source.read_bytes(),before)
        with ZipFile(bundle) as z:
            self.assertEqual(z.read('learned/mp_test_war_policy.csv'),b'BWPOLICY1,1\nsmg,2,3,4,5,6\n')
            self.assertNotIn('learned/all_war_policy.csv',z.namelist())
            self.assertIn(b'\nset bots_policy_id',z.read('suggested.cfg'))
        _,other=self.reviewed(source,'stricter.zip',min_samples=600)
        self.assertNotEqual(other['policy_id'],result['policy_id'])
        build(self.base/'public.zip',self.root,bundle,result['policy_id'],'v5-beta1')
        with self.assertRaises(FileExistsError):
            self.reviewed(source)

    def test_fail_closed_thresholds_and_fallback(self):
        source=self.bundle()
        for kwargs in ({'min_samples':499},{'min_groups':4},{'min_samples':1001},{'min_groups':11}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                self.reviewed(source,**kwargs)

    def test_manifest_integrity_and_review_tamper(self):
        source=self.bundle()
        manifest=self.candidate/'profiles/manifest.json'
        original=manifest.read_bytes()
        manifest.write_bytes(original+b' ')
        with self.assertRaises(ValueError):
            self.reviewed(source)
        manifest.write_bytes(original)
        bundle,result=self.reviewed(source)
        with ZipFile(bundle) as z:
            data={n:z.read(n) for n in z.namelist()}
        data['review.json']+=b' '
        bad=self.base/'tampered.zip'
        with ZipFile(bad,'w') as z:
            for n,raw in data.items():z.writestr(n,raw)
        with self.assertRaises(ValueError):
            build(self.base/'bad.zip',self.root,bad,result['policy_id'],'v5-beta1')
