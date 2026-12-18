import unittest

from policy_report import report


class PolicyReportTests(unittest.TestCase):
    def test_aggregation_and_experiment_separation(self):
        identity = 'id=v2|map=mp_terminal|mode=war|influence=10'
        load = f'BWPOLICY|load|{identity}|global=8|mode_rows=7|map_rows=3'
        minute = (f'BWPOLICY|minute|{identity}|crouch=10,2,4|sprint=20,0,10'
                  '|ads=5,0,5|turn=100,2,100|scope0=5|scope1=20|scope2=100|scope3=10')
        result = report([load, '[ 60050] ' + minute, minute, minute.replace('id=v2', 'id=v3'),
                         minute.replace('scope3=10', 'scope3=99'), 'BWLEARNED|3|start|mp_terminal|war'])
        self.assertEqual(result['rejected'], 1)
        first, second = result['groups']
        self.assertEqual(first['loads'], 1)
        self.assertEqual(first['last_load']['map_rows'], '3')
        self.assertEqual(first['minutes'], 2)
        self.assertEqual(first['actions']['crouch'], dict(hits=20, misses=4, changed=8))
        self.assertEqual(first['scopes']['map_class'], 200)
        self.assertEqual(second['id'], 'v3')
        self.assertEqual(second['minutes'], 1)

    def test_missing_invalid_and_zero_hits(self):
        identity = 'id=v2|map=mp_dome|mode=war|influence=10'
        result = report([f'BWPOLICY|load|{identity}|global=missing|mode_rows=invalid|map_rows=missing',
                         f'BWPOLICY|minute|{identity}|crouch=0,1,0|sprint=0,1,0|ads=0,0,0|turn=0,5,0|scope0=0|scope1=0|scope2=0|scope3=0'])
        self.assertEqual(result['rejected'], 0)
        self.assertEqual(result['groups'][0]['actions']['turn']['misses'], 5)
        self.assertEqual(result['groups'][0]['last_load']['mode_rows'], 'invalid')

    def test_reject_malformed(self):
        self.assertEqual(report(['BWPOLICY|minute|id=x', 'BWPOLICY|unknown|id=x'])['rejected'], 2)


if __name__ == '__main__':
    unittest.main()
