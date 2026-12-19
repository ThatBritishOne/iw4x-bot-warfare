import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import tempfile
import unittest

from context import export_context, summarise
from pipeline import collect


START = 'BWTELEMETRY|3|start|mp_terminal|war\n'
SAMPLE = 'BWCONTEXT|1|mp_terminal|war|1000|1|1|12|3|0|1|150|crouch|90\n'


class ContextTests(unittest.TestCase):
    def test_valid_and_invalid(self):
        out = io.StringIO()
        rows = [START, SAMPLE, SAMPLE.replace('|12|3|', '|12|9|'),
                SAMPLE.replace('mp_terminal', 'mp_rust'), 'BWLEARNED|3|ignored\n']
        self.assertEqual(export_context(rows, out), (1, 2))
        row = next(csv.DictReader(io.StringIO(out.getvalue())))
        self.assertEqual(row['air_threat'], '3')
        self.assertEqual(row['segment'], '1')

    def test_cross_batch_and_missing_marker(self):
        self.assertEqual(export_context([SAMPLE], io.StringIO()), (0, 1))
        out = io.StringIO()
        self.assertEqual(export_context([SAMPLE], out, '3|start|mp_terminal|war', 4), (1, 0))
        self.assertEqual(next(csv.DictReader(io.StringIO(out.getvalue())))['segment'], '4')

    def test_incremental_context_collection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / 'console.log'
            log.write_text(START + SAMPLE)
            args = argparse.Namespace(directory=root/'context', log=log, days=30, max_mib=10,
                                      min_free_mib=1, batch_mib=1, baseline=False, learned=False, context=True)
            collect(args)
            collect(args)
            with log.open('a') as stream:
                stream.write(SAMPLE.replace('|1000|', '|2000|'))
            collect(args)
            report = summarise(args.directory)
            self.assertEqual(report['archives'], 2)
            self.assertEqual(report['groups'][0]['samples'], 2)
            self.assertEqual(report['groups'][0]['roof_fraction'], 1)
            self.assertTrue(json.loads((args.directory/'state.json').read_text())['contextual'])
            args.context = False
            with self.assertRaises(SystemExit):
                collect(args)

    def test_rotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root/'console.log'
            args = argparse.Namespace(directory=root/'context', log=log, days=30, max_mib=10,
                                      min_free_mib=1, batch_mib=1, baseline=False, learned=False, context=True)
            log.write_text(START + SAMPLE)
            collect(args)
            log.rename(root/'old.log')
            log.write_text(START + SAMPLE)
            collect(args)
            self.assertEqual(summarise(args.directory)['groups'][0]['samples'], 2)


if __name__ == '__main__':
    unittest.main()
