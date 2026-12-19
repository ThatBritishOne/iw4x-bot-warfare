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
                     'bots_streak_priority', 'bots_human_fairness', 'bots_skill_awareness',
                     'bots_telemetry_context'):
            self.assertIn(f'setdvar( "{name}", 0 )', MAIN)
        self.assertLess(MAIN.index('loadNamedPersonalities();'), MAIN.index('level thread onPlayerConnect();'))
        self.assertIn('self phase12ContextSample();', MAIN)
        self.assertIn('self.bw_life_streak = 0;', MAIN)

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
