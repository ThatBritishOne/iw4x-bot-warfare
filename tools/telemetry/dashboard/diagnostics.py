"""Bounded console diagnostic summaries; no raw log lines leave the server."""
import re

TAIL_BYTES = 4 * 1024 * 1024
IDENTITY = re.compile(r'[A-Za-z0-9_.-]{1,64}')
STALL = re.compile(r'BWDIAG\|[^\r\n]*\bSTALL\b')
ERROR = re.compile(r'script (?:runtime|compile) error', re.I)


def tail(path):
    with path.open('rb') as f:
        size = f.seek(0, 2)
        f.seek(max(0, size - TAIL_BYTES))
        if size > TAIL_BYTES:
            f.readline()
        return f.read(TAIL_BYTES).decode('utf-8', 'replace').splitlines()


def performance(lines):
    """Summarise actual BWPERF batches, not CPU readings or rates per second."""
    astar = dict(reports=0, calls=0, empty=0, nodes=0, peak_nodes=None)
    tactical = dict(reports=0, allowed=0, dropped=0)
    rejected = stalls = errors = 0
    for line in lines:
        stalls += bool(STALL.search(line))
        errors += bool(ERROR.search(line))
        _, marker, payload = line.partition('BWPERF|')
        if not marker:
            continue
        try:
            kind, *fields = payload.strip().split('|')
            if kind not in ('astar', 'tactical'):
                # Other valid BWPERF categories are not currently summarised.
                continue
            values = dict(field.split('=', 1) for field in fields)
            if len(values) != len(fields):
                raise ValueError('duplicate field')
            keys = ('calls', 'empty', 'nodes', 'max_nodes') if kind == 'astar' else ('allowed', 'dropped')
            counts = {k: int(values[k]) for k in keys}
            if any(not 0 <= v <= 2**31-1 for v in counts.values()):
                raise ValueError('invalid counter')
            if kind == 'astar':
                if counts['empty'] > counts['calls']:
                    raise ValueError('invalid empty count')
                astar['reports'] += 1
                for k in ('calls', 'empty', 'nodes'):
                    astar[k] += counts[k]
                astar['peak_nodes'] = max(astar['peak_nodes'] or 0, counts['max_nodes'])
            else:
                tactical['reports'] += 1
                for k in ('allowed', 'dropped'):
                    tactical[k] += counts[k]
        except (KeyError, ValueError):
            rejected += 1
    astar['calls_per_report'] = astar['calls']/astar['reports'] if astar['reports'] else None
    astar['nodes_per_call'] = astar['nodes']/astar['calls'] if astar['calls'] else None
    return dict(astar=astar, tactical=tactical, stalls=stalls, script_error_markers=errors,
                rejected=rejected)


def latest_policy(lines, parser):
    if parser is None:
        return None
    for line in reversed(lines):
        if 'BWPOLICY|' not in line:
            continue
        groups = parser([line])['groups']
        if groups:
            g = groups[0]
            if all(IDENTITY.fullmatch(g[k]) for k in ('id', 'map', 'mode')):
                try:
                    influence = int(g['influence'])
                except ValueError:
                    continue
                if 0 <= influence <= 100:
                    return dict(id=g['id'], map=g['map'], mode=g['mode'],
                                influence=influence)
    return None


def summarise(lines, parser):
    policy = parser(lines) if parser is not None else None
    ids = sorted({g['id'] for g in policy['groups'] if IDENTITY.fullmatch(g['id'])}) if policy else []
    return dict(performance=performance(lines), policy=policy, policy_ids=ids,
                latest_policy=latest_policy(lines, parser))
