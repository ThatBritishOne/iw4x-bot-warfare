"""Incremental, read-only telemetry index. No training dependencies."""
import csv
import gzip
import math
import re
import zlib
from collections import Counter, OrderedDict, deque
from pathlib import Path

ARCHIVE = re.compile(r'(\d+)-(\d+)-[0-9a-f]{20}\.csv\.gz')
LABEL = re.compile(r'[A-Za-z0-9_\-]{1,64}')
COHORTS = ('human', 'baseline', 'learned')
STANCES = ('stand', 'crouch', 'prone')
CELL = 128
MAX_PREVIOUS = 4096
MAX_ROWS = 100_000
MAX_MAP_MODES = 128
MAX_CELLS = 25_000
REPLAY_ROWS = 1500


def optional(row, field):
    v = row.get(field)
    return int(v) if v not in ('', None) else None


def parse(row):
    m, mode = row['map'], row['gametype']
    if not LABEL.fullmatch(m) or not LABEL.fullmatch(mode):
        raise ValueError('invalid map or mode')
    numbers = [int(row[k]) for k in ('time_ms', 'connection_id', 'segment', 'x', 'y', 'z', 'vx', 'vy', 'vz')]
    time, player, segment, x, y, z, vx, vy, vz = numbers
    life, ads = optional(row, 'life'), optional(row, 'ads_percent')
    fire = int(row['recent_fire'])
    stance = row['stance']
    if (min(time, segment) < 0 or player < 1 or max(abs(x), abs(y), abs(z)) > 131072
            or max(abs(vx), abs(vy), abs(vz)) > 100000 or stance not in STANCES
            or fire not in (0, 1) or (life is not None and life < 0)
            or (ads is not None and not 0 <= ads <= 100)):
        raise ValueError('invalid telemetry')
    yaw = optional(row, 'yaw_cd')
    if yaw is not None and abs(yaw) > 36000:
        raise ValueError('invalid yaw')
    profile, skill = optional(row, 'personality'), optional(row, 'skill')
    if profile not in range(7):
        profile = None
    if skill not in range(1, 8):
        skill = None
    return (m, mode), segment, player, (time, x, y, z, vx, vy, vz, stance, life, ads, fire, yaw, profile, skill)


def valid_dt(a, b):
    dt = b[0] - a[0]
    if not 0 < dt <= 1500 or a[8] is None or a[8] != b[8]:
        return 0
    return dt if math.dist(a[1:4], b[1:4]) <= dt else 0


def overlap(a, b):
    sa, sb = sum(a.values()), sum(b.values())
    if not sa or not sb:
        return None
    return round(100 * sum(min(a[k] / sa, b[k] / sb) for k in a.keys() | b.keys()), 2)


class Bucket:
    def __init__(self):
        self.rows = self.transitions = self.ms = self.speed_ms = 0
        self.groups = set()
        self.hist = {k: Counter() for k in ('coverage', 'speed', 'stance', 'stationary', 'ads', 'firing')}
        self.replay = deque(maxlen=REPLAY_ROWS)
        self.replay_group = None
        self.profiles = {}

    def observe(self, group, player, obs, old):
        self.rows += 1
        if group != self.replay_group:
            self.replay.clear()
            self.replay_group = group
        # Only actual observations; no extrapolation or model inference.
        self.replay.append([obs[0], player, obs[1], obs[2], obs[3], obs[7], obs[8], obs[11], obs[12], obs[13]])
        if old is None:
            return
        dt = valid_dt(old, obs)
        if not dt:
            return
        speed = math.hypot(old[4], old[5])
        cell = (old[1] // CELL, old[2] // CELL)
        if cell not in self.hist['coverage'] and len(self.hist['coverage']) >= MAX_CELLS:
            raise ValueError('spatial cell limit reached')
        self.transitions += 1
        self.ms += dt
        self.speed_ms += speed * dt
        self.groups.add(group)
        self.hist['coverage'][cell] += dt
        self.hist['speed'][min(40, int(speed // 50))] += dt
        self.hist['stance'][old[7]] += dt
        self.hist['stationary'][speed < 32] += dt
        self.hist['firing'][old[10]] += dt
        if old[12] is not None and old[12:] == obs[12:]:
            profile = self.profiles.setdefault((old[12], old[13]), Counter())
            profile['ms'] += dt
            profile['speed_ms'] += speed*dt
            profile['stationary'] += dt * (speed < 32)
            profile['crouch'] += dt * (old[7] == 'crouch')
            profile['firing'] += dt * old[10]
        if old[9] is not None:
            self.hist['ads'][min(4, old[9] // 25)] += dt

    def summary(self, detail=False):
        percent = lambda n, d: round(100 * n / d, 2) if d else None
        a = self.hist['ads']
        result = dict(samples=self.rows, transitions=self.transitions, seconds=round(self.ms/1000, 3),
                      matches=len(self.groups), stationary=percent(self.hist['stationary'][True], self.ms),
                      speed=round(self.speed_ms/self.ms, 1) if self.ms else None,
                      crouch=percent(self.hist['stance']['crouch'], self.ms),
                      prone=percent(self.hist['stance']['prone'], self.ms),
                      firing=percent(self.hist['firing'][1], self.ms),
                      ads=percent(sum(v for k, v in a.items() if k >= 2), sum(a.values())))
        if detail:
            result['personalities'] = [
                dict(profile=p, skill=k, seconds=round(v['ms']/1000, 2),
                     speed=round(v['speed_ms']/v['ms'], 1),
                     stationary=percent(v['stationary'], v['ms']),
                     crouch=percent(v['crouch'], v['ms']),
                     firing=percent(v['firing'], v['ms']))
                for (p,k),v in sorted(self.profiles.items(), key=lambda item: (item[0][0], item[0][1] or 0))]
            result['cells'] = [[x, y, v] for (x, y), v in self.hist['coverage'].items()]
            result['replay'] = sorted(self.replay, key=lambda r: r[0])
        return result


class CohortIndex:
    def __init__(self, root, cohort, max_archives):
        self.root = Path(root)
        self.directory = self.root if self.root.name == 'archives' else self.root / 'archives'
        # Also accept a flat archive export directory.
        if not self.directory.is_dir() and any(self.root.glob('*.csv.gz')):
            self.directory = self.root
        self.cohort = cohort
        self.max_archives = max_archives
        self.reset()

    def reset(self):
        self.files = []
        self.buckets = {}
        self.previous = OrderedDict()
        self.generation = None
        self.invalid = self.excluded = 0
        self.bad_archives = []
        self.total_files = self.bytes = 0
        self.latest = None

    def scan(self):
        entries = []
        for path in self.directory.glob('*.csv.gz'):
            m = ARCHIVE.fullmatch(path.name)
            if m and path.is_file():
                try:
                    st = path.stat()
                except FileNotFoundError:
                    continue
                entries.append((int(m[1]), int(m[2]), path, st.st_size, st.st_mtime_ns))
        entries.sort()
        total = len(entries)
        # Keep a stable bounded window. When capacity is reached, rebuild
        # with headroom (rather than re-reading the whole window every minute).
        if self.files and self.files[0] in entries:
            tail = entries[entries.index(self.files[0]):]
            if len(tail) <= self.max_archives:
                entries = tail
        if len(entries) > self.max_archives:
            entries = entries[-max(1, self.max_archives * 4 // 5):]
        # Rebuild when retention removes an indexed archive or a file changes.
        if entries[:len(self.files)] != self.files:
            self.reset()
        self.total_files = total
        self.bytes = sum(e[3] for e in entries)
        self.latest = max((e[4] / 1e9 for e in entries), default=None)
        for entry in entries[len(self.files):]:
            gen, _, path, _, _ = entry
            if gen != self.generation:
                self.previous.clear()
                self.generation = gen
            # Read the complete archive first: CRC/truncation errors cannot
            # partially contribute to the dashboard.
            try:
                with gzip.open(path, 'rt', encoding='utf-8', newline='') as handle:
                    rows = []
                    for row in csv.DictReader(handle):
                        if len(rows) >= MAX_ROWS:
                            raise ValueError('archive exceeds row limit')
                        if (row.get('cohort') or 'human') != self.cohort:
                            rows.append('excluded')
                        else:
                            try:
                                rows.append(parse(row))
                            except (ValueError, KeyError, TypeError, OverflowError):
                                rows.append(None)
            except (OSError, EOFError, UnicodeError, csv.Error, ValueError, zlib.error) as exc:
                self.bad_archives.append(f'{path.name}: {type(exc).__name__}')
                self.previous.clear()
                self.files.append(entry)
                continue
            for row in rows:
                if row == 'excluded':
                    self.excluded += 1
                    self.previous.clear()
                    continue
                if row is None:
                    self.invalid += 1
                    self.previous.clear()
                    continue
                key, segment, player, obs = row
                group = (gen, segment)
                pkey = (gen, segment, key, player)
                old = self.previous.pop(pkey, None)
                self.previous[pkey] = obs
                if len(self.previous) > MAX_PREVIOUS:
                    self.previous.popitem(last=False)
                if key not in self.buckets:
                    if len(self.buckets) >= MAX_MAP_MODES:
                        raise ValueError('map/mode limit reached')
                    self.buckets[key] = Bucket()
                self.buckets[key].observe(group, player, obs, old)
            self.files.append(entry)

    def status(self):
        return dict(archives=len(self.files), total_archives=self.total_files, indexed_bytes=self.bytes,
                    latest=self.latest, invalid=self.invalid, excluded=self.excluded,
                    unreadable=len(self.bad_archives), truncated=self.total_files > len(self.files),
                    present=self.directory.is_dir(),
                    samples=sum(b.rows for b in self.buckets.values()))


def compare(human, other):
    result = {}
    for metric in ('coverage', 'speed', 'stance', 'stationary', 'ads', 'firing'):
        a = human.hist[metric] if human else Counter()
        b = other.hist[metric] if other else Counter()
        # ADS can be absent in legacy schema. No fabricated zeros.
        # Match counts apply to the map/mode as a whole, not the ADS subset;
        # label the scores as exploratory map-mode aggregates.
        eligible = (human and other and min(len(human.groups), len(other.groups)) >= 2
                    and min(sum(a.values()), sum(b.values())) >= 30000)
        result[metric] = overlap(a, b) if eligible else None
    return result
