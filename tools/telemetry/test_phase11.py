import gzip
import json
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from candidate import decision, validate_dataset
from compare_summary import summary
from prepare_training import prepare, digest
from release_candidate import release
from snapshot import snapshot


class Phase11Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def dataset(self, name, groups, cohort='human'):
        root = self.root/name
        root.mkdir()
        (root/'report.json').write_text(json.dumps(dict(cohort=cohort,counts={},groups={})))
        for s in ('train','validation','test'):
            with (root/(s+'.jsonl')).open('w') as f:
                if s=='train':
                    for i in groups:
                        for j in range(i%5+1):
                            group = f'1:{i}:mp_{i%4}:war'
                            f.write(json.dumps(dict(group=group,dt_ms=250,features={'sample':j}))+'\n')
        return root

    def test_frozen_unseen_and_integrity(self):
        ref = self.dataset('v2',range(8))
        source = self.dataset('v3',range(24))
        dest = self.root/'new'
        result = prepare(source,ref,dest)
        self.assertTrue(all(n>=3 for n in result['groups'].values()))
        m=validate_dataset(dest)
        self.assertFalse(set(g for g,s in m['assignment'].items() if s=='test') & m['reference_group_hashes'].keys())
        dup=self.root/'repeat'
        prepare(source,ref,dup,frozen=dest/'split_manifest.json')
        self.assertEqual(digest(dest/'split_manifest.json'),digest(dup/'split_manifest.json'))
        with (dest/'test.jsonl').open('a') as f:
            f.write('{}\n')
        with self.assertRaises(ValueError):validate_dataset(dest)

    def test_insufficient_and_wrong_cohort(self):
        source=self.dataset('v3',range(9))
        ref=self.dataset('v2',range(8))
        with self.assertRaises(ValueError):prepare(source,ref,self.root/'new')
        bots=self.dataset('bots',range(20),'learned')
        with self.assertRaises(ValueError):prepare(bots,ref,self.root/'other')
        self.assertFalse((self.root/'new').exists())

    def test_decision(self):
        results=[dict(reference={'loss':1},candidate={'loss':.9}) for _ in range(3)]
        self.assertTrue(decision(results)['recommended_for_live_trial'])
        results[1]['candidate']['loss']=1.8
        self.assertFalse(decision(results)['recommended_for_live_trial'])

    def test_snapshot(self):
        roots=[]
        for name in ('h','b','l'):
            root=self.root/name/'archives';root.mkdir(parents=True);roots.append(root.parent)
            with gzip.open(root/('1-0-'+'a'*20+'.csv.gz'),'wt') as f:f.write('sample\n')
            (root/'secret.log').write_text('not archived')
        out=self.root/'snapshot.tar.gz'
        result=snapshot(*roots,out,max_mib=1,min_free_mib=1)
        self.assertEqual(sum(result['archives'].values()),3)
        with tarfile.open(out) as tar:
            self.assertEqual(len(tar.getnames()),3)
            self.assertTrue(all(n.endswith('.csv.gz') for n in tar.getnames()))
        prior=digest(out)
        with self.assertRaises(ValueError):snapshot(*roots,out,max_mib=1,min_free_mib=1)
        self.assertEqual(prior,digest(out))
        with self.assertRaises(ValueError):snapshot(roots[0],self.root/'missing',roots[2],out,max_mib=1,min_free_mib=1,replace=True)
        self.assertEqual(prior,digest(out))

    def test_similarity_missing(self):
        result=summary({'rows':[dict(map='mp_test',metric='Speed',baseline={'score':80},learned={'score':82}),
                                dict(map='mp_test',metric='Stance',baseline={'score':None},learned={'score':99})]})
        self.assertEqual(result['paired'],1)
        self.assertEqual(result['mean_delta'],2)

    def fake_candidate(self):
        root=self.root/'v3';(root/'profiles').mkdir(parents=True)
        (root/'model.pt').write_bytes(b'test checkpoint fixture, not real weights')
        split={'assignment':{str(i):'test' for i in range(3)},'reference_group_hashes':{}}
        (root/'split_manifest.json').write_text(json.dumps(split))
        c=dict(candidate_sha256=digest(root/'model.pt'),split_sha256=digest(root/'split_manifest.json'),
               per_group=[dict(group=str(i),reference={'loss':1},candidate={'loss':.9}) for i in range(3)])
        (root/'comparison.json').write_text(json.dumps(c))
        (root/'metrics.json').write_text('{}')
        (root/'profiles/all_all_policy.csv').write_text('BWPOLICY1,1\nall,2,3,4,5,6')
        (root/'profiles/manifest.json').write_text(json.dumps(dict(checkpoint_sha256=c['candidate_sha256'],minimum=100,
            profiles={'all_all_policy.csv':{'all':dict(preferences=[2,3,4,5,6],samples=100,groups=3)}})))
        version={'version':'v3','files':{p.relative_to(root).as_posix():digest(p) for p in root.rglob('*') if p.is_file()}}
        (root/'version.json').write_text(json.dumps(version))
        return root

    def test_release_and_tamper(self):
        root=self.fake_candidate()
        path=self.root/'release.zip'
        release(root,path)
        with zipfile.ZipFile(path) as z:
            self.assertEqual(set(z.namelist()),{'learned/all_all_policy.csv','release.json','suggested.cfg'})
        (root/'profiles/all_all_policy.csv').write_text('bad')
        with self.assertRaises(ValueError):release(root,self.root/'bad.zip')


if __name__=='__main__':
    unittest.main()
