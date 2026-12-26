"""Strict public-policy format: known categories and five bounded integers only."""
import csv
import hashlib
import io
import json
import re
import stat
from pathlib import Path
from zipfile import ZipFile

CLASSES = frozenset(('all', 'none', 'rifle', 'smg', 'mg', 'lmg', 'sniper', 'pistol',
                     'grenade', 'spread', 'shotgun', 'rocketlauncher', 'riotshield'))
MODES = frozenset(('all', 'war', 'dm', 'dom', 'sd', 'sab', 'koth', 'ctf', 'dem',
                   'dd', 'oneflag', 'arena', 'gtnw', 'infect', 'gg', 'oitc'))
PUBLIC_ID = re.compile(r'v[0-9]{1,6}(?:-beta[0-9]{1,3})?')
PREFIX = 'userraw/scriptdata/learned/'
MARKER = PREFIX + 'public_policy.id'


def validate(profiles, maps):
    allowed = {f'{m}_{mode}_policy.csv' for m in set(maps) | {'all'} for mode in MODES}
    if not 1 <= len(profiles) <= 256 or 'all_all_policy.csv' not in profiles:
        raise ValueError('Public policy requires a global fallback')
    result = {}
    for name, raw in sorted(profiles.items()):
        if name not in allowed or len(raw) > 4096:
            raise ValueError('Unknown map/mode or oversized policy')
        rows = list(csv.reader(io.StringIO(raw.decode('ascii')), strict=True))
        if not 2 <= len(rows) <= len(CLASSES)+1 or rows[0] != ['BWPOLICY1', str(len(rows)-1)]:
            raise ValueError('Invalid public policy header')
        entries = {}
        for row in rows[1:]:
            if (len(row) != 6 or row[0] not in CLASSES or row[0] in entries
                    or any(not re.fullmatch(r'0|[1-9][0-9]{0,2}', v) or int(v)>100 for v in row[1:])):
                raise ValueError('Invalid public policy category or preference')
            entries[row[0]] = row[1:]
        if name == 'all_all_policy.csv' and 'all' not in entries:
            raise ValueError('Global policy lacks all-class fallback')
        # Rebuild the entire file: no source formatting, comments, extra fields or metadata.
        result[name] = ('BWPOLICY1,'+str(len(entries))+'\n' +
                        ''.join(','.join([c,*entries[c]])+'\n' for c in sorted(entries))).encode('ascii')
    return result


def approved_bundle(path, approval, public_id, maps):
    if not approval or not PUBLIC_ID.fullmatch(public_id or ''):
        raise ValueError('An explicit live-trial approval ID and public version (e.g. v4-beta1) are required')
    with ZipFile(Path(path)) as z:
        infos = z.infolist()
        if (len(infos)>258 or sum(i.file_size for i in infos)>2*1024*1024
                or len({i.filename for i in infos})!=len(infos)
                or any(i.is_dir() or stat.S_ISLNK(i.external_attr >> 16) for i in infos)):
            raise ValueError('Unsafe policy archive')
        data = {i.filename:z.read(i) for i in infos}
    release = json.loads(data['release.json'])
    sha = release['checkpoint_sha256']
    if (not re.fullmatch(r'[0-9a-f]{64}',sha) or release['policy_id'] != approval
            or not approval.endswith('-'+sha[:8]) or release['experimental_override'] is not False
            or release['comparison']['recommended_for_live_trial'] is not True):
        raise ValueError('Candidate identity or approval does not match')
    inventory = release['profile_sha256']
    if set(data) != {'release.json','suggested.cfg'} | {'learned/'+n for n in inventory}:
        raise ValueError('Unexpected bundle contents')
    profiles = {n:data['learned/'+n] for n in inventory}
    if any(hashlib.sha256(raw).hexdigest()!=inventory[n] for n,raw in profiles.items()):
        raise ValueError('Profile hash mismatch')
    return validate(profiles,maps)
