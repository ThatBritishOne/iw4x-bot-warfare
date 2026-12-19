"""Freeze deterministic match-group splits and an unseen reference-model holdout."""
import argparse
import hashlib
import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

SPLITS = ('train', 'validation', 'test')


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def scan(root):
    root = Path(root)
    report = json.loads((root / 'report.json').read_text(encoding='utf-8'))
    if report.get('cohort', 'human') != 'human':
        raise ValueError('Only human datasets may be used for training or reference exposure')
    stats, hashes, source_splits = Counter(), {}, {}
    for split in SPLITS:
        path = root / (split + '.jsonl')
        with path.open('rb') as stream:
            for raw in stream:
                if not raw.strip():
                    continue
                row = json.loads(raw)
                group = row['group']
                if not isinstance(group, str) or not group:
                    raise ValueError('Invalid group identity')
                if source_splits.setdefault(group, split) != split:
                    raise ValueError(f'Group occurs in more than one source split: {group}')
                if not 0 < row['dt_ms'] <= 1500:
                    raise ValueError('Unexpected transition gap')
                stats[group] += 1
                hashes.setdefault(group, hashlib.sha256()).update(raw if raw.endswith(b'\n') else raw+b'\n')
    if not stats:
        raise ValueError('Empty dataset')
    return stats, {g: h.hexdigest() for g, h in hashes.items()}, source_splits


def choose(stats, candidates, target, minimum, reserve, salt):
    """Pick groups nearest the row target, preferring new maps where possible."""
    candidates = set(candidates)
    selected, maps, rows = [], set(), 0
    while len(candidates) > reserve and (len(selected) < minimum or rows < target):
        def rank(g):
            # Group IDs have the form generation:segment:map:mode.
            mapname = g.split(':')[-2] if ':' in g else g
            return (mapname in maps, abs(target - rows - stats[g]),
                    hashlib.sha256((salt + g).encode()).hexdigest())
        group = min(candidates, key=rank)
        if len(selected) >= minimum and abs(target-rows-stats[group]) >= abs(target-rows):
            break
        selected.append(group)
        maps.add(group.split(':')[-2] if ':' in group else group)
        rows += stats[group]
        candidates.remove(group)
    if len(selected) < minimum:
        raise ValueError('Not enough eligible independent groups; collect more complete matches')
    return set(selected)


def prepare(source, reference, output, minimum=3, fraction=.15, frozen=None):
    source, reference, output = map(Path, (source, reference, output))
    if minimum < 3 or not 0 < fraction < .4:
        raise ValueError('Require at least three groups per split and fraction in (0, 0.4)')
    if output.exists():
        raise ValueError('Use a new output directory; never overwrite a frozen evaluation dataset')
    stats, hashes, _ = scan(source)
    old, old_hashes, _ = scan(reference)
    # Even a reference group which gained more rows is treated as exposed.
    eligible = set(stats) - set(old)
    if frozen:
        prior = json.loads(Path(frozen).read_text(encoding='utf-8'))
        if prior['reference_group_hashes'] != old_hashes:
            raise ValueError('Reference exposure differs from the frozen manifest')
        assignment = prior['assignment']
        if set(assignment) != set(stats) or prior['group_hashes'] != hashes:
            raise ValueError('Frozen manifest requires the exact original group contents')
        if not set(assignment.values()) <= set(SPLITS):
            raise ValueError('Invalid frozen split')
    else:
        target = sum(stats.values()) * fraction
        if len(stats) < 3 * minimum or len(eligible) < minimum:
            raise ValueError('Insufficient groups for a grouped train/validation/test split and unseen reference holdout')
        test = choose(stats, eligible, target, minimum, 0, 'test')
        # Keep at least minimum groups for each remaining split.
        if len(stats) - len(test) < 2 * minimum:
            raise ValueError('Not enough remaining train and validation groups')
        val = choose(stats, set(stats) - test, target, minimum, minimum, 'validation')
        assignment = {g: 'test' if g in test else 'validation' if g in val else 'train' for g in stats}
    if any(assignment[g] == 'test' for g in old.keys() & stats.keys()):
        raise ValueError('Reference exposure overlaps test')
    group_counts = Counter(assignment.values())
    if any(group_counts[s] < minimum for s in SPLITS):
        raise ValueError('Not enough groups in each split')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / 'dataset'
        stage.mkdir()
        counts = Counter()
        handles = {s: (stage / (s + '.jsonl')).open('wb') for s in SPLITS}
        try:
            for split in SPLITS:
                with (source / (split + '.jsonl')).open('rb') as stream:
                    for raw in stream:
                        if not raw.strip():
                            continue
                        group = json.loads(raw)['group']
                        assigned = assignment[group]
                        handles[assigned].write(raw if raw.endswith(b'\n') else raw+b'\n')
                        counts[assigned] += 1
        finally:
            for handle in handles.values():
                handle.close()
        if any(counts[s] != sum(stats[g] for g in stats if assignment[g] == s) for s in SPLITS):
            raise ValueError('Dataset changed during preparation')
        report = json.loads((source / 'report.json').read_text(encoding='utf-8'))
        report['counts'].update({s: counts[s] for s in SPLITS})
        report['groups'] = dict(group_counts)
        report['warnings'] = [w for w in report.get('warnings',[]) if not w.startswith('No examples in ')] + ['Group identity comes from collector generation and map-start segment; verify session boundaries.']
        report['split_strategy'] = 'frozen_grouped_reference_unseen'
        (stage / 'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        check_stats, check_hashes, check_splits = scan(stage)
        if check_stats != stats or check_hashes != hashes or check_splits != assignment:
            raise ValueError('Source changed or malformed JSONL during preparation')
        manifest = dict(version=1, assignment=assignment, group_hashes=hashes,
                        reference_group_hashes=old_hashes, counts=dict(counts),
                        groups=dict(group_counts), minimum_groups=minimum,
                        fraction=fraction, files={s: digest(stage/(s+'.jsonl')) for s in SPLITS})
        (stage / 'split_manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n', encoding='utf-8')
        stage.rename(output)
    return {'rows': dict(counts), 'groups': dict(group_counts),
            'reference_groups_excluded_from_test': len(set(stats) & set(old)),
            'unseen_test_groups': group_counts['test']}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source')
    p.add_argument('reference', help='Exact dataset used to train and validate the deployed model (all splits excluded from the new test)')
    p.add_argument('output')
    p.add_argument('--min-groups', type=int, default=3)
    p.add_argument('--fraction', type=float, default=.15)
    p.add_argument('--frozen', help='Reproduce a previously frozen split on identical source contents')
    a = p.parse_args()
    print(json.dumps(prepare(a.source, a.reference, a.output, a.min_groups, a.fraction, a.frozen), indent=2))
