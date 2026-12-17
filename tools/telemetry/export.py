"""Export schema-1 and schema-2 Bot Warfare telemetry from a single server console log."""
import argparse
import csv
import sys

FIELDS = ['segment', 'map', 'gametype', 'time_ms', 'connection_id', 'x', 'y', 'z', 'vx', 'vy', 'vz', 'stance', 'weapon_class', 'recent_fire', 'life', 'ads_percent', 'on_ground', 'health']


def export(source, destination, initial_context="", initial_segment=0):
    writer = csv.writer(destination)
    writer.writerow(FIELDS)
    segment = initial_segment
    context = initial_context.split("|")[2:] if initial_context else None
    accepted = rejected = 0
    for line in source:
        _, marker, payload = line.partition('BWTELEMETRY|')
        if not marker:
            continue
        version, _, payload = payload.partition('|')
        if version not in ('1', '2'):
            rejected += 1
            continue
        parts = payload.strip().split('|')
        if len(parts) == 3 and parts[0] == 'start' and all(parts[1:]):
            segment += 1
            context = parts[1:]
            continue
        if context is None or len(parts) != (12 if version == '1' else 16) or parts[0] != 'sample':
            rejected += 1
            continue
        try:
            values = [int(v) for v in parts[1:9]]
            fire = int(parts[11])
            extra = [int(v) for v in parts[12:]] if version == '2' else ['', '', '', '']
            if version == '2' and (extra[0] < 0 or not 0 <= extra[1] <= 100 or extra[2] not in (0, 1) or extra[3] < 0):
                raise ValueError('invalid extended sample')
            if values[0] < 0 or values[1] < 1 or fire not in (0, 1):
                raise ValueError('invalid sample')
            if parts[9] not in ('stand', 'crouch', 'prone') or not parts[10]:
                raise ValueError('invalid stance or class')
        except ValueError:
            rejected += 1
            continue
        writer.writerow([segment, *context, *values, parts[9], parts[10], fire, *extra])
        accepted += 1
    return accepted, rejected


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input')
    parser.add_argument('output')
    args = parser.parse_args()
    with open(args.input, encoding='utf-8', errors='replace') as source, open(args.output, 'w', encoding='utf-8', newline='') as destination:
        accepted, rejected = export(source, destination)
    print(f'Exported {accepted} samples; rejected {rejected} records.', file=sys.stderr)
