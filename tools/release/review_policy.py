"""Create a private, separately identified policy variant for live review; no training or deployment."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from tempfile import TemporaryDirectory

if __package__:
    from .package import ROOT, inventory
    from .public_policy import canonical_json, read_bundle, review_profiles, reviewed_id, sha256
else:
    from package import ROOT, inventory
    from public_policy import canonical_json, read_bundle, review_profiles, reviewed_id, sha256


def review(candidate, bundle, output, min_samples=500, min_groups=5, root=ROOT):
    candidate, bundle, output = map(Path,(candidate,bundle,output))
    if output.exists():
        raise FileExistsError(output)
    maps = {Path(n).name[:-7] for _,n in inventory(root)
            if n.startswith('userraw/scriptdata/waypoints/') and n.endswith('_wp.csv')}
    release, source, data = read_bundle(bundle,maps)
    version = json.loads((candidate/'version.json').read_text(encoding='utf-8'))
    manifest_raw = (candidate/'profiles/manifest.json').read_bytes()
    manifest = json.loads(manifest_raw)
    if (version['files'].get('profiles/manifest.json') != sha256(manifest_raw)
            or manifest['checkpoint_sha256'] != release['checkpoint_sha256']
            or version['version']+'-'+release['checkpoint_sha256'][:8] != release['policy_id']
            or version['files'].get('model.pt') != release['checkpoint_sha256']
            or sha256((candidate/'model.pt').read_bytes()) != release['checkpoint_sha256']):
        raise ValueError('Source manifest or candidate identity mismatch')
    for n in source:
        raw = (candidate/'profiles'/n).read_bytes()
        if raw != data['learned/'+n] or version['files'].get('profiles/'+n) != sha256(raw):
            raise ValueError('Candidate profile provenance mismatch')
    entries = manifest['profiles']
    original, filtered = review_profiles(entries,maps,min_samples,min_groups)
    if original != source:
        raise ValueError('Source manifest preferences differ from verified bundle')
    hashes = {n:sha256(raw) for n,raw in filtered.items()}
    report = dict(format=1,parent_policy_id=release['policy_id'],
                  checkpoint_sha256=release['checkpoint_sha256'],
                  source_bundle_sha256=sha256(bundle.read_bytes()),
                  source_manifest_sha256=sha256(manifest_raw),
                  min_samples=min_samples,min_groups=min_groups,entries=entries,
                  parent_comparison=release['comparison'],
                  retained_sha256=hashes)
    report_bytes = canonical_json(report)
    policy_id = reviewed_id(release['policy_id'],report_bytes)
    metadata = dict(policy_id=policy_id,parent_policy_id=release['policy_id'],
                    checkpoint_sha256=release['checkpoint_sha256'],
                    comparison=release['comparison'],comparison_scope='parent_checkpoint_offline_only',
                    experimental_override=False,profile_sha256=hashes,review_sha256=sha256(report_bytes))
    output.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive write: never overwrite the original or an earlier review.
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)/'review.zip'
        with ZipFile(stage,'w',ZIP_DEFLATED) as z:
            for n,raw in filtered.items():
                z.writestr('learned/'+n,raw)
            z.writestr('release.json',canonical_json(metadata))
            z.writestr('review.json',report_bytes)
            z.writestr('suggested.cfg',f'// Private trial only; parent offline result does not validate this variant.\nset bots_learned_policy "1"\nset bots_learned_policy_influence "10"\nset bots_policy_id "{policy_id}"\nset bots_policy_diag "1"\n')
        with output.open('xb') as dst:
            try:
                dst.write(stage.read_bytes())
            except BaseException:
                dst.close()
                output.unlink(missing_ok=True)
                raise
    total = sum(len(v) for v in entries.values())
    retained = sum(raw.count(b'\n')-1 for raw in filtered.values())
    return dict(policy_id=policy_id,parent_policy_id=release['policy_id'],
                profiles=len(filtered),retained_categories=retained,excluded_categories=total-retained,
                excluded_files=sorted(set(source)-set(filtered)),min_samples=min_samples,min_groups=min_groups,
                output=str(output),status='private_live_trial_required')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('bundle',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--min-samples',type=int,default=500)
    parser.add_argument('--min-groups',type=int,default=5)
    args=parser.parse_args()
    print(json.dumps(review(args.candidate,args.bundle,args.output,args.min_samples,args.min_groups),indent=2))
