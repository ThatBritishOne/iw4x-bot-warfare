import tempfile
import unittest
from pathlib import Path

from benchmark import compare, frame_metrics, log_metrics

class BenchmarkTests(unittest.TestCase):
    def test_regression_and_duration(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a.csv';b=Path(tmp)/'b.csv'
            a.write_text('frame_ms\n'+'10\n'*200)
            b.write_text('frame_ms\n'+'20\n'*100)
            r=compare(a,b)
            self.assertEqual(r['before']['fps'],100)
            self.assertEqual(r['after']['low_1pct_fps'],50)
            self.assertTrue(r['similar_duration'])
            self.assertFalse(r['screening_pass'])
            self.assertIn('p99_ms',r['regression_flags'])
            self.assertTrue(compare(a,a)['screening_pass'])
            b.write_text('frame_ms\nnan\n')
            with self.assertRaises(ValueError): frame_metrics(b)
    def test_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'console.log'
            p.write_text('BWDIAG|1|1000|HB|tick=1;driftms=40;players=2\n'
                         'BWDIAG|2|2000|STALL|driftms=300\nscript compile error\n')
            r=log_metrics(p)
            self.assertEqual(r['heartbeat_p99_ms'],40)
            self.assertEqual(r['stall_markers'],1)
            self.assertEqual(r['error_markers'],1)
