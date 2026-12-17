import csv
import gzip
import io
import tempfile
import unittest
from pathlib import Path
from export import export
from dataset import build


class BaselineTests(unittest.TestCase):
    def test_separation(self):
        lines = ['BWTELEMETRY|3|start|mp_test|war', 'BWBASELINE|3|start|mp_test|war']
        for t in (1000, 2000):
            sample = f'3|sample|{t}|1|0|0|0|0|0|0|stand|smg|0|1|0|1|100|0|0|0|ump45_mp'
            lines.extend(['BWTELEMETRY|' + sample, 'BWBASELINE|' + sample + '|2|5'])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for baseline in (False, True):
                output = io.StringIO()
                self.assertEqual(export(lines, output, baseline=baseline), (2, 0))
                rows = list(csv.DictReader(io.StringIO(output.getvalue())))
                self.assertEqual(rows[0].get('cohort'), 'baseline' if baseline else None)
                with gzip.open(root / f'1-{int(baseline)}-{"a"*20}.csv.gz', 'wt') as dest:
                    dest.write(output.getvalue())
            for cohort in ('human', 'baseline'):
                report = build(root, root / cohort, cohort=cohort)
                self.assertEqual(report['counts']['excluded_cohort'], 2)
                self.assertEqual(sum(report['counts'].get(s, 0) for s in ('train','validation','test')), 1)


if __name__ == '__main__':
    unittest.main()
