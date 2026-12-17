import unittest
from extract_calibration import calibration


def fixture(yaw, p, q):
    return '{"classname" "worldspawn" '+yaw+'}\n'+''.join('{"targetname" "minimap_corner" "origin" "%s %s 0"}' % v for v in (p,q))


class CalibrationTests(unittest.TestCase):
    def test_square_expansion(self):
        c = calibration(fixture('', (0,0),(100,50)),100,100)
        self.assertEqual(c['world_to_pixel'], [0,-1,75,-1,0,100])
        self.assertTrue(c['north_yaw_defaulted'])

    def test_rotated(self):
        c = calibration(fixture('"northyaw" "90"',(0,0),(100,100)),100,100)
        for actual, expected in zip(c['world_to_pixel'],[1,0,0,0,-1,100]):
            self.assertAlmostEqual(actual,expected)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            calibration(fixture('',(0,0),(0,100)),100,100)


if __name__ == '__main__':
    unittest.main()
