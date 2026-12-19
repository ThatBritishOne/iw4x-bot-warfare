"""Summarise paired similarity rows without inventing results for missing observations."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean


def summary(report):
    deltas = defaultdict(list)
    maps = defaultdict(list)
    for row in report['rows']:
        a = row.get('baseline',{}).get('score')
        b = row.get('learned',{}).get('score')
        if a is None or b is None:
            continue
        if not all(math.isfinite(v) and 0 <= v <= 100 for v in (a,b)):
            raise ValueError('Invalid similarity score')
        deltas[row['metric']].append(b-a)
        maps[row['map']].append(b-a)
    def summarise(values):
        return dict(paired=len(values), mean_delta=mean(values) if values else None,
                    improved=sum(v>0 for v in values), worsened=sum(v<0 for v in values),
                    unchanged=sum(v==0 for v in values))
    result = summarise([v for values in deltas.values() for v in values])
    result.update(total_rows=len(report['rows']), by_metric={k:summarise(v) for k,v in sorted(deltas.items())},
                  by_map={k:summarise(v) for k,v in sorted(maps.items())},
                  interpretation='Unweighted paired stratum overlap; descriptive, not causal or model accuracy.')
    return result


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',help='JSON output from similarity.py')
    a=p.parse_args()
    print(json.dumps(summary(json.loads(Path(a.report).read_text(encoding='utf-8'))),indent=2))
