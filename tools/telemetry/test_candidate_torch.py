"""Small end-to-end smoke test; requires the local training environment."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from candidate import run
from prepare_training import prepare


@unittest.skipUnless(importlib.util.find_spec('torch'), 'PyTorch is only required on the training PC')
class CandidateTorchTest(unittest.TestCase):
    def test_training_export(self):
        import torch
        from train_model import model
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,n in [('reference',6),('source',18)]:
                d=root/name;d.mkdir()
                (d/'report.json').write_text('{"cohort":"human","counts":{},"groups":{}}')
                for split in ('train','validation','test'):
                    with (d/(split+'.jsonl')).open('w') as f:
                        if split!='train':continue
                        for g in range(n):
                            for _ in range(30):
                                row=dict(group=f'1:{g}:mp_test:war',map='mp_test',gametype='war',dt_ms=250,
                                         features=dict(stance='stand',weapon_class='rifle',on_ground=1,recent_fire=1,
                                                       forward_velocity=100,right_velocity=0,ads_percent=80),
                                         targets=dict(stance='stand',forward_velocity=100,right_velocity=0,ads_percent=80,
                                                      recent_fire=1,on_ground=1,attack_pressed=1,weapon_switch=0,
                                                      yaw_rate=0,pitch_rate=0))
                                f.write(json.dumps(row)+'\n')
            torch.save(model().state_dict(),root/'ref.pt')
            prepare(root/'source',root/'reference',root/'prepared')
            result=run(root/'prepared',root/'ref.pt',root/'candidate',epochs=1,patience=1,device='cpu',threads=1)
            self.assertGreaterEqual(result['groups'],3)
            self.assertTrue((root/'candidate/profiles/all_all_policy.csv').exists())
            self.assertTrue((root/'candidate/version.json').exists())


if __name__=='__main__':
    unittest.main()
