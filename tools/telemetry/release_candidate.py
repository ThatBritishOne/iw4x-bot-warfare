"""Verify candidate provenance and create a manual, non-deploying policy bundle."""
import argparse
import csv
import json
import re
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from prepare_training import digest
from candidate import decision

LABEL = re.compile(r'[a-zA-Z0-9_-]{1,64}')
PROFILE = re.compile(r'[a-z0-9_]{1,140}_policy\.csv')


def release(root, output, override=False):
    root, output = Path(root), Path(output)
    if output.exists():
        raise ValueError('Use a new release file')
    version = json.loads((root/'version.json').read_text(encoding='utf-8'))
    if not LABEL.fullmatch(version['version']):
        raise ValueError('Unsafe version label')
    required = {'model.pt','comparison.json','metrics.json','split_manifest.json','profiles/manifest.json'}
    if not required <= version['files'].keys():
        raise ValueError('Candidate manifest lacks required files')
    for name, expected in version['files'].items():
        rel = PurePosixPath(name)
        if rel.is_absolute() or '..' in rel.parts or '\\' in name:
            raise ValueError('Unsafe manifest path')
        file = root.joinpath(*rel.parts)
        if file.resolve().is_relative_to(root.resolve()) is False or digest(file) != expected:
            raise ValueError(f'Hash mismatch: {name}')
    comp = json.loads((root/'comparison.json').read_text(encoding='utf-8'))
    if comp['candidate_sha256'] != digest(root/'model.pt') or comp['split_sha256'] != digest(root/'split_manifest.json'):
        raise ValueError('Comparison provenance mismatch')
    summary = decision(comp['per_group'])
    split = json.loads((root/'split_manifest.json').read_text(encoding='utf-8'))
    test = {g for g,s in split['assignment'].items() if s == 'test'}
    observed = [r['group'] for r in comp['per_group']]
    if set(observed) != test or len(observed) != len(test) or test & split['reference_group_hashes'].keys():
        raise ValueError('Comparison group coverage or independence mismatch')
    if not summary['recommended_for_live_trial'] and not override:
        raise ValueError('Candidate did not pass offline review; do not deploy. Explicit --experimental-override packages it only for investigation.')
    manifest = json.loads((root/'profiles/manifest.json').read_text(encoding='utf-8'))
    if manifest['checkpoint_sha256'] != comp['candidate_sha256']:
        raise ValueError('Profile checkpoint mismatch')
    profiles = manifest['profiles']
    if 'all_all_policy.csv' not in profiles or 'all' not in profiles['all_all_policy.csv']:
        raise ValueError('Global fallback profile required')
    actual = {p.name for p in (root/'profiles').glob('*_policy.csv')}
    if actual != set(profiles):
        raise ValueError('Profile inventory mismatch')
    for name, entries in profiles.items():
        if not PROFILE.fullmatch(name) or not 1 <= len(entries) <= 64:
            raise ValueError('Invalid profile file')
        path = root/'profiles'/name
        if version['files'].get('profiles/'+name) != digest(path):
            raise ValueError('Missing or mismatched profile hash')
        with path.open(encoding='utf-8',newline='') as f:
            rows = list(csv.reader(f))
        if rows[0] != ['BWPOLICY1',str(len(entries))] or len(rows) != len(entries)+1:
            raise ValueError('Invalid profile header')
        seen = set()
        for row in rows[1:]:
            if len(row) != 6 or not re.fullmatch(r'[a-z0-9_]{1,64}',row[0]) or row[0] in seen:
                raise ValueError('Invalid policy row')
            seen.add(row[0])
            vals = [int(v) for v in row[1:]]
            entry = entries[row[0]]
            if vals != entry['preferences'] or any(not 0 <= v <= 100 for v in vals) or entry['samples'] < max(100,manifest['minimum']) or entry['groups'] < 2:
                raise ValueError('Invalid policy values or sample support')
        if seen != set(entries):
            raise ValueError('Profile classes differ from manifest')
    policy_id = version['version'] + '-' + comp['candidate_sha256'][:8]
    if len(policy_id)>64:
        raise ValueError('Policy identifier too long')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        path = Path(temp)/'bundle.zip'
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
            for name in sorted(profiles):
                z.write(root/'profiles'/name,'learned/'+name)
            z.writestr('release.json',json.dumps(dict(policy_id=policy_id,comparison=summary,
                        experimental_override=not summary['recommended_for_live_trial'],
                        checkpoint_sha256=comp['candidate_sha256'],
                        profile_sha256={n:digest(root/'profiles'/n) for n in sorted(profiles)}),indent=2)+'\n')
            z.writestr('suggested.cfg',f'// Merge into your own configuration; not a complete server cfg.\nset bots_learned_policy "1"\nset bots_learned_policy_influence "10"\nset bots_policy_id "{policy_id}"\nset bots_policy_diag "1"\n')
        path.rename(output)
    return dict(policy_id=policy_id, profiles=len(profiles), output=str(output), comparison=summary)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidate')
    p.add_argument('output')
    p.add_argument('--experimental-override',action='store_true')
    a=p.parse_args()
    print(json.dumps(release(a.candidate,a.output,a.experimental_override),indent=2))
