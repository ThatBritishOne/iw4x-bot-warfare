import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from server import optional_data


class CandidatePanelTests(unittest.TestCase):
    def test_aggregate_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            args=SimpleNamespace(human=root,log=None,model_dir=None,candidate_dir=root)
            self.assertIsNone(optional_data(args)['candidate'])
            (root/'comparison.json').write_text(json.dumps(dict(
                reference_loss=.3,candidate_loss=.2,groups=3,wins=2,
                per_group=[{'group':'private'}])))
            candidate=optional_data(args)['candidate']
            self.assertTrue(candidate['recommended_for_live_trial'])
            self.assertNotIn('per_group',candidate)
            (root/'comparison.json').write_text('{"reference_loss":-1,"candidate_loss":0,"groups":3,"wins":2}')
            self.assertIsNone(optional_data(args)['candidate'])


if __name__=='__main__':
    unittest.main()
