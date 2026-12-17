import json
import tempfile
import unittest
from pathlib import Path
import torch
from train_model import model
from export_model import export


class ExportTest(unittest.TestCase):
    def test_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            net = model()
            for p in net.parameters():
                p.data.zero_()
            torch.save(net.state_dict(), root / 'model.pt')
            (root / 'report.json').write_text('{"cohort":"human"}')
            rows = [dict(map='mp_terminal', gametype='war', group=str(i % 2), dt_ms=250, features=dict(stance='stand', weapon_class='rifle', recent_fire=1, on_ground=1), targets=dict(stance='stand')) for i in range(100)]
            (root / 'train.jsonl').write_text('\n'.join(map(json.dumps, rows)))
            export(root / 'model.pt', root, root / 'out')
            self.assertEqual((root / 'out/mp_terminal_war_policy.csv').read_text(), 'BWPOLICY1,1\nrifle,33,0,0,0,33')
            self.assertTrue((root / 'out/all_all_policy.csv').exists())
            (root / 'report.json').write_text('{"cohort":"baseline"}')
            with self.assertRaises(ValueError):
                export(root / 'model.pt', root, root / 'other')


if __name__ == '__main__':
    unittest.main()
