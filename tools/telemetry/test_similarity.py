import unittest
from collections import Counter
from similarity import overlap, metrics

class SimilarityTests(unittest.TestCase):
    def test_overlap(self):
        self.assertAlmostEqual(overlap(Counter(a=1,b=1), Counter(a=2,b=2)), 100)
        self.assertEqual(overlap(Counter(a=1), Counter(b=1)), 0)
        self.assertEqual(overlap(Counter(a=1,b=1), Counter(a=1)), 50)
        self.assertIsNone(overlap(Counter(), Counter(a=1)))
    def test_missing(self):
        result = dict(metrics({'features':dict(vx=0,vy=0,x=-1,y=0,stance='stand')}))
        self.assertTrue(result['Stationary'])
        self.assertEqual(result['Coverage'],(-1,0))
        self.assertNotIn('ADS',result)

if __name__ == '__main__': unittest.main()
