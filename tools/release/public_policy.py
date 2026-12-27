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


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical_json(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'))+'\n').encode('ascii')


def read_bundle(path, maps, reviewed=False):
    """Verify archive structure, provenance and canonical policy format."""
    with ZipFile(Path(path)) as z:
        infos = z.infolist()
        if (len(infos)>259 or sum(i.file_size for i in infos)>2*1024*1024
                or len({i.filename for i in infos})!=len(infos)
                or any(i.is_dir() or stat.S_ISLNK(i.external_attr >> 16) for i in infos)):
            raise ValueError('Unsafe policy archive')
        data = {i.filename:z.read(i) for i in infos}
    release = json.loads(data['release.json'])
    sha = release['checkpoint_sha256']
    policy_id = release['policy_id']
    if (not re.fullmatch(r'[0-9a-f]{64}',sha) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',policy_id)
            or release['experimental_override'] is not False
            or release['comparison']['recommended_for_live_trial'] is not True):
        raise ValueError('Candidate identity or offline recommendation does not match')
    inventory = release['profile_sha256']
    metadata = {'release.json','suggested.cfg'} | ({'review.json'} if reviewed else set())
    if set(data) != metadata | {'learned/'+n for n in inventory}:
        raise ValueError('Unexpected bundle contents (public packaging requires a reviewed bundle)')
    profiles = {n:data['learned/'+n] for n in inventory}
    if any(sha256(raw)!=inventory[n] for n,raw in profiles.items()):
        raise ValueError('Profile hash mismatch')
    if not reviewed and (not policy_id.endswith('-'+sha[:8]) or 'review_sha256' in release):
        raise ValueError('Expected original, unreviewed candidate bundle')
    return release, validate(profiles,maps), data


def review_profiles(entries, maps, min_samples, min_groups):
    """Return canonical original and filtered profiles; fail closed on unsupported fallback."""
    if type(min_samples) is not int or type(min_groups) is not int or min_samples < 500 or min_groups < 5:
        raise ValueError('Review minimums are 500 observations and five match groups')
    original, filtered = {}, {}
    for name, classes in entries.items():
        all_rows, kept = [], []
        for category, entry in sorted(classes.items()):
            vals = entry['preferences']
            samples, groups = entry['samples'], entry['groups']
            if (type(samples) is not int or type(groups) is not int or samples < 100
                    or groups < 2 or groups > samples or not isinstance(vals,list)
                    or len(vals)!=5 or any(type(v) is not int or not 0<=v<=100 for v in vals)):
                raise ValueError('Invalid source support or preferences')
            row = ','.join([category,*map(str,vals)])+'\n'
            all_rows.append(row)
            if samples >= min_samples and groups >= min_groups:
                kept.append(row)
        def encode(rows):
            return ('BWPOLICY1,'+str(len(rows))+'\n'+''.join(rows)).encode('ascii')
        original[name] = encode(all_rows)
        if kept:
            filtered[name] = encode(kept)
    return validate(original,maps), validate(filtered,maps)


def reviewed_id(parent, report_bytes):
    label = parent.rsplit('-',1)[0]+'-reviewed-'+sha256(report_bytes)[:16]
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',label):
        raise ValueError('Invalid reviewed policy ID')
    return label


def approved_bundle(path, approval, public_id, maps):
    if not approval or not PUBLIC_ID.fullmatch(public_id or ''):
        raise ValueError('Explicit reviewed live-trial approval ID and public version required')
    release, profiles, data = read_bundle(path,maps,reviewed=True)
    report_bytes = data['review.json']
    report = json.loads(report_bytes)
    parent = report['parent_policy_id']
    if (report['format'] != 1 or release['policy_id'] != approval
            or approval != reviewed_id(parent,report_bytes)
            or release['review_sha256'] != sha256(report_bytes)
            or release['parent_policy_id'] != parent
            or release['checkpoint_sha256'] != report['checkpoint_sha256']
            or not parent.endswith('-'+release['checkpoint_sha256'][:8])
            or release['comparison_scope'] != 'parent_checkpoint_offline_only'
            or release['comparison'] != report['parent_comparison']
            or any(not re.fullmatch(r'[0-9a-f]{64}',report[k]) for k in ('source_bundle_sha256','source_manifest_sha256'))):
        raise ValueError('Reviewed policy identity or provenance mismatch')
    _, expected = review_profiles(report['entries'],maps,report['min_samples'],report['min_groups'])
    if profiles != expected or report['retained_sha256'] != {n:sha256(raw) for n,raw in expected.items()}:
        raise ValueError('Reviewed policy does not match audit report')
    return profiles
