"""Lightweight integration checks. These do not compile or execute GSC."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2] / 'maps' / 'mp' / 'bots'
MAIN = (ROOT/'_bot.gsc').read_text()
INTERNAL = (ROOT/'_bot_internal.gsc').read_text()
SCRIPT = (ROOT/'_bot_script.gsc').read_text()
UTILITY = (ROOT/'_bot_utility.gsc').read_text()


class SourceTests(unittest.TestCase):
    def test_opt_in_defaults_and_hooks(self):
        for name in ('bots_personality_named', 'bots_air_shelter', 'bots_streak_preserve',
                     'bots_streak_priority',
                     'bots_telemetry_context'):
            self.assertIn(f'setdvar( "{name}", 0 )', MAIN)
        self.assertLess(MAIN.index('loadNamedPersonalities();'), MAIN.index('level thread onPlayerConnect();'))
        self.assertIn('self phase12ContextSample();', MAIN)
        self.assertIn('self.bw_life_streak = 0;', MAIN)

    def test_default_perception_preserves_explicit_settings(self):
        config = ROOT.parents[2]/'config'
        compatibility = (config/'compatibility.cfg').read_text()
        for name in ('bots_human_perception', 'bots_human_fairness', 'bots_skill_awareness'):
            self.assertIn(f'if ( getdvar( "{name}" ) == "" )\n\t\tsetdvar( "{name}", 1 );', MAIN)
            self.assertIn(f'set {name} "0"', compatibility)

    def test_shared_range_for_scan_and_fire(self):
        scan = INTERNAL.split('target_loop( obj_info )\n{', 1)[1]
        self.assertIn('visionRange = self humanEngagementRange( self getcurrentweapon() );', scan)
        self.assertIn('daDist <= visionRange * visionRange', scan)
        firing = INTERNAL.split('isInRange( dist, curweap )\n{', 1)[1].split('\n}\n', 1)[0]
        self.assertIn('return true;', firing)
        self.assertLess(firing.index('self isusingremote()'), firing.index('self humanEngagementRange( curweap )'))
        self.assertIn('if ( dist > range * range )', firing)
        self.assertIn('dist > level.bots_maxshotgundistance', firing)
        visible = INTERNAL.split('phase12PlayerVisible( player, bonePos )\n{', 1)[1].split('\n}\n', 1)[0]
        self.assertIn('range = self humanEngagementRange( self getcurrentweapon() );', visible)
        self.assertIn('return checkTraceForBone( eye, bonePos );', visible)
        helper = INTERNAL.split('humanEngagementRange( weap )\n{', 1)[1].split('\n}\n', 1)[0]
        self.assertIn('self humanWeaponRange( range, weap )', helper)
        self.assertIn('self phase12Awareness()', helper)
        self.assertIn('72 + ( self phase12Skill() ) * 4', helper)

    def test_new_helpers_declared_once(self):
        functions = re.findall(r'(?m)^((?:phase12\w+|loadNamedPersonalities|namedPersonalityIndex))\(', MAIN+INTERNAL+SCRIPT+UTILITY)
        self.assertEqual(len(functions), len(set(functions)))
        for name in ('phase12AirThreat', 'phase12Shelter', 'phase12PlayerVisible',
                     'phase12AirInterrupt', 'phase12ContextSample', 'phase12Awareness'):
            self.assertIn(name, functions)

    def test_fairness_gates(self):
        self.assertIn('fair && isplayer( ent )', INTERNAL)
        self.assertIn('!self phase12PlayerVisible( target, aimpos )', INTERNAL)
        self.assertIn('candidate.trace_time && isplayer( candidate.entity )', INTERNAL)
        self.assertIn('return self.bot.target.last_seen_pos;', SCRIPT)
        self.assertIn('pos = player.bw_radar_shot_pos;', SCRIPT)
        self.assertIn('performancePermit( "tactical", limit )', INTERNAL)
        self.assertIn('BWCONTEXT|1|', UTILITY)


if __name__ == '__main__':
    unittest.main()
