import unittest
from dataset import angle_delta, transition, observation, split_for


class DatasetTests(unittest.TestCase):
    def test_wrap(self):
        self.assertEqual(angle_delta(179, -179), 2)
        self.assertEqual(angle_delta(-179, 179), -2)

    def test_transition(self):
        row = dict(time_ms='1000', x='0', y='0', z='0', vx='10', vy='0', vz='0', recent_fire='0', stance='stand', weapon_class='smg', life='1', yaw_cd='17900', pitch_cd='0')
        a = observation(row)
        b = observation(dict(row, time_ms='1250', yaw_cd='-17900'))
        self.assertEqual(transition(a,b,1500)['yaw_rate'], 8)
        self.assertIsNone(transition(a,dict(b,life=2),1500))
        self.assertIsNone(transition(a,dict(b,time_ms=4000),1500))
        self.assertIsNone(transition(a,dict(b,x=10000),1500))
        self.assertIsNone(transition(a,b,1500)['weapon_switch'])

    def test_split(self):
        self.assertEqual(split_for('123:1:map:war'), split_for('123:1:map:war'))


if __name__ == '__main__':
    unittest.main()
