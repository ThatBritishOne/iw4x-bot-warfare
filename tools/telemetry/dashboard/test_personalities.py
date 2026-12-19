import unittest
from store import Bucket, parse

class PersonalityTests(unittest.TestCase):
    def test_profile_time(self):
        row=dict(map='mp_test',gametype='war',segment='1',connection_id='1',time_ms='0',
                 x='0',y='0',z='0',vx='40',vy='0',vz='0',stance='crouch',life='1',
                 recent_fire='1',personality='2',skill='4',ads_percent='50')
        _,_,_,a=parse(row)
        row.update(time_ms='1000',x='40')
        _,_,_,b=parse(row)
        bucket=Bucket()
        bucket.observe((1,1),1,a,None)
        bucket.observe((1,1),1,b,a)
        p=bucket.summary(True)['personalities'][0]
        self.assertEqual((p['profile'],p['skill'],p['seconds'],p['crouch']),(2,4,1,100))
        row.update(time_ms='2000',x='80',skill='5')
        _,_,_,c=parse(row)
        bucket.observe((1,1),1,c,b)
        self.assertEqual(bucket.summary(True)['personalities'][0]['seconds'],1)
        self.assertEqual(bucket.replay[-1][-2:], [2,5])

    def test_event_summary(self):
        from diagnostics import events
        data=events(['BWSUMMARY|map=mp_test|air_shelter_hold=2|private=123',
                     'BWSUMMARY|map=mp_test|air_shelter_selected=4',
                     'BWSUMMARY|map=mp_test|air_shelter_hold=-3'])
        self.assertEqual(data['mp_test'],dict(windows=2,counts={'air_shelter_hold':2,'air_shelter_selected':4}))
