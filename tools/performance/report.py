"""Summarise BWPERF counters from one captured server log, without dependencies."""
import argparse
import json
import re
from collections import defaultdict

FIELDS = {'astar': ('calls', 'empty', 'nodes', 'max_nodes'),
          'tactical': ('allowed', 'dropped'), 'events': ('allowed', 'dropped')}


def summarize(lines):
    totals = defaultdict(dict)
    windows = defaultdict(int)
    rejected = 0
    for line in lines:
        match = re.search(r'BWPERF\|([^|\s]+)((?:\|\w+=\d+)+)', line)
        if not match:
            if 'BWPERF|' in line:
                rejected += 1
            continue
        kind, raw = match.groups()
        values = {k: int(v) for k, v in re.findall(r'\|(\w+)=(\d+)', raw)}
        if kind not in FIELDS or set(values) != set(FIELDS[kind]):
            rejected += 1
            continue
        windows[kind] += 1
        for key, value in values.items():
            old = totals[kind].get(key, 0)
            totals[kind][key] = max(old, value) if key == 'max_nodes' else old + value
    return {'reports': dict(windows), 'counters': dict(totals), 'rejected': rejected}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log')
    args = parser.parse_args()
    with open(args.log, encoding='utf-8', errors='replace') as source:
        print(json.dumps(summarize(source), indent=2))
