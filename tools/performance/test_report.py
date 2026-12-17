import unittest
from report import summarize


class ReportTest(unittest.TestCase):
    def test_totals(self):
        result = summarize(['BWPERF|astar|calls=2|empty=1|nodes=20|max_nodes=15',
                            'BWPERF|astar|calls=3|empty=0|nodes=30|max_nodes=12',
                            'BWPERF|tactical|allowed=8|dropped=2', 'BWPERF|bad'])
        self.assertEqual(result['counters']['astar'], dict(calls=5, empty=1, nodes=50, max_nodes=15))
        self.assertEqual(result['rejected'], 1)

    def test_empty(self):
        self.assertEqual(summarize([])['reports'], {})
