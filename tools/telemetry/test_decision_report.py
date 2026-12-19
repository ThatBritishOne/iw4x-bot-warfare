import tempfile
import unittest
from pathlib import Path

from decision_report import read, render

RECORD='BWTRACE|1|mp_test|war|1000|2|1|100|200|0|9000|2|4|650|3500|1|500|1|2|1|1|6|12|1|300|400|0|0'

class TraceTests(unittest.TestCase):
    def test_valid_rejected_and_bound(self):
        rows, counts=read([RECORD,RECORD.replace('|3500|','|90000|'),RECORD],1)
        self.assertEqual(counts,dict(accepted=2,rejected=1,retained=1))
        self.assertEqual(rows[0]['enemy_streak'],12)
    def test_marker_and_restart(self):
        rows,_=read([RECORD, 'BWTELEMETRY|3|start|mp_test|war',RECORD,
                     RECORD.replace('|1000|','|500|',1)])
        self.assertEqual([r['segment'] for r in rows],[0,1,2])
    def test_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/'log';out=Path(tmp)/'report.html'
            log.write_text(RECORD)
            self.assertEqual(render(log,out)['accepted'],1)
            self.assertIn('mp_test',out.read_text())
            self.assertNotIn('/*DATA*/',out.read_text())
