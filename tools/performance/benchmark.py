"""Compare matched, operator-captured frame times and console logs."""
import argparse
import csv
import json
import math
import re
from pathlib import Path

from report import summarize


def percentile(values, q):
    return sorted(values)[max(0, math.ceil(len(values)*q)-1)]


def frame_metrics(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        rows = csv.DictReader(source)
        if 'frame_ms' not in (rows.fieldnames or []):
            raise ValueError('CSV requires frame_ms header (milliseconds per displayed frame)')
        frames = []
        for row in rows:
            v = float(row['frame_ms'])
            if not math.isfinite(v) or not 0 < v <= 60000:
                raise ValueError('Invalid frame time')
            frames.append(v)
            if len(frames)>2_000_000:
                raise ValueError('Capture exceeds 2 million frames')
    if len(frames)<100:
        raise ValueError('At least 100 frames required')
    n = max(1, math.ceil(len(frames)*.01))
    return dict(frames=len(frames), seconds=sum(frames)/1000,
                fps=1000*len(frames)/sum(frames),
                low_1pct_fps=1000*n/sum(sorted(frames)[-n:]),
                p95_ms=percentile(frames,.95), p99_ms=percentile(frames,.99),
                over_50_ms_pct=100*sum(v>50 for v in frames)/len(frames))


def log_metrics(path):
    drift=[]; errors=stalls=0
    def observe(lines):
        nonlocal errors,stalls
        for line in lines:
            errors += bool(re.search(r'script (?:runtime|compile) error',line,re.I))
            stalls += bool(re.search(r'BWDIAG\|[^\n]*\|STALL\|',line))
            m=re.search(r'BWDIAG\|[^\n]*\|HB\|[^\n]*driftms=(-?\d+)',line)
            if m: drift.append(int(m[1]))
            yield line
    with Path(path).open(encoding='utf-8',errors='replace') as source:
        perf=summarize(observe(source))
    perf.update(error_markers=errors,stall_markers=stalls,heartbeat_samples=len(drift),
                heartbeat_p99_ms=percentile(drift,.99) if drift else None)
    return perf


def compare(before, after, before_log=None, after_log=None, tolerance=10):
    a,b=frame_metrics(before),frame_metrics(after)
    delta={k:100*(b[k]/a[k]-1) if a[k] else None for k in ('fps','low_1pct_fps','p95_ms','p99_ms','over_50_ms_pct')}
    flags=[k for k in ('fps','low_1pct_fps') if delta[k]<-tolerance]
    flags += [k for k in ('p95_ms','p99_ms') if delta[k]>tolerance]
    comparable= min(a['seconds'],b['seconds'])/max(a['seconds'],b['seconds'])>=.9
    result=dict(before=a,after=b,delta_percent=delta,regression_flags=flags,tolerance_percent=tolerance,
                similar_duration=comparable,screening_pass=comparable and not flags,
                caveat='Single matched capture screening only; hardware, map, population, settings and workload must be controlled. Not proof of a gameplay improvement.')
    if before_log and after_log:
        result['console']={'before':log_metrics(before_log),'after':log_metrics(after_log)}
        if result['console']['after']['error_markers'] or result['console']['after']['stall_markers']:
            result['screening_pass']=False
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('before');p.add_argument('after')
    p.add_argument('--before-log');p.add_argument('--after-log');p.add_argument('--tolerance',type=float,default=10)
    p.add_argument('--strict',action='store_true',help='Exit 1 on screening failure')
    a=p.parse_args()
    if bool(a.before_log)!=bool(a.after_log) or not math.isfinite(a.tolerance) or not 0<=a.tolerance<=100:
        p.error('Supply both logs or neither; tolerance must be 0–100')
    result=compare(a.before,a.after,a.before_log,a.after_log,a.tolerance)
    print(json.dumps(result,indent=2))
    if a.strict and not result['screening_pass']: raise SystemExit(1)
