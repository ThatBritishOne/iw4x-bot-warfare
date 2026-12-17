"""Summarize observed health loss and movement following firing samples.

These are observational proxies, not confirmed damage events or causal outcomes.
"""
from collections import Counter, OrderedDict
import math
import re


class Engagements:
    def __init__(self, max_gap=2500):
        self.max_gap = max_gap
        self.previous = OrderedDict()

    def reset(self):
        self.previous.clear()

    def observe(self, key, row, stats):
        try:
            life = int(row['life'])
            health = int(row['health'])
            time = int(row['time_ms'])
            pos = tuple(int(row[k]) for k in ('x', 'y', 'z'))
            fire = int(row['recent_fire'])
            weapon = row['weapon_class']
            stance = row['stance']
            if life < 0 or health <= 0 or time < 0 or fire not in (0, 1):
                raise ValueError('Invalid observation')
        except (ValueError, TypeError, KeyError):
            self.previous.pop(key, None)
            return
        old = self.previous.pop(key, None)
        self.previous[key] = (life, health, time, pos, fire, weapon, stance)
        if len(self.previous) > 4096:
            self.previous.popitem(last=False)
        if not old or old[0] != life or not 0 < time - old[2] <= self.max_gap or not old[4]:
            return
        if not re.fullmatch(r'[A-Za-z0-9_]{1,32}', old[5]) or old[5] in ('none', 'unknown'):
            return
        if old[6] not in ('stand', 'crouch', 'prone'):
            return
        distance = math.dist(pos, old[3])
        # Exclude implausible displacements (teleports or discontinuities).
        if distance > 1000 * (time - old[2]) / 1000:
            return
        movement = 'stationary' if distance < 32 else 'moving'
        group = stats.setdefault(old[5], {}).setdefault(old[6] + '_' + movement, Counter())
        group['intervals'] += 1
        group['health_loss_intervals'] += int(health < old[1])
        group['net_health_loss'] += max(0, old[1] - health)
        group['health_gain_intervals'] += int(health > old[1])
