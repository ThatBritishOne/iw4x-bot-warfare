"""Export schema-1, schema-2 and schema-3 Bot Warfare telemetry from a single server console log."""
import argparse
import csv
import sys

FIELDS = ['segment', 'map', 'gametype', 'time_ms', 'connection_id', 'x', 'y', 'z', 'vx', 'vy', 'vz', 'stance', 'weapon_class', 'recent_fire', 'life', 'ads_percent', 'on_ground', 'health', 'pitch_cd', 'yaw_cd', 'attack_pressed', 'weapon']


def export(source, destination, initial_context="", initial_segment=0, baseline=False, learned=False):
    if baseline and learned:
        raise ValueError("Choose one cohort")
    bot = baseline or learned
    writer = csv.writer(destination)
    writer.writerow(FIELDS + (["cohort", "personality", "skill"] if bot else []))
    segment = initial_segment
    context = initial_context.split("|")[2:] if initial_context else None
    accepted = rejected = 0
    for line in source:
        _, marker, payload = line.partition('BWLEARNED|' if learned else 'BWBASELINE|' if baseline else 'BWTELEMETRY|')
        if not marker:
            continue
        version, _, payload = payload.partition('|')
        if version not in ('1', '2', '3'):
            rejected += 1
            continue
        parts = payload.strip().split('|')
        if len(parts) == 3 and parts[0] == 'start' and all(parts[1:]):
            segment += 1
            context = parts[1:]
            continue
        metadata = []
        if bot and version == '3' and len(parts) == 22:
            try:
                metadata = ['learned' if learned else 'baseline', int(parts[-2]), int(parts[-1])]
            except ValueError:
                rejected += 1
                continue
            parts = parts[:-2]
        if bot and not metadata:
            rejected += 1
            continue
        if context is None or len(parts) != {'1': 12, '2': 16, '3': 20}[version] or parts[0] != 'sample':
            rejected += 1
            continue
        try:
            values = [int(v) for v in parts[1:9]]
            fire = int(parts[11])
            extra = [int(v) for v in parts[12:16]] if version != '1' else ['', '', '', '']
            if version != '1' and (extra[0] < 0 or not 0 <= extra[1] <= 100 or extra[2] not in (0, 1) or extra[3] < 0):
                raise ValueError('invalid extended sample')
            motion = ['', '', '', '']
            if version == '3':
                motion = [int(v) for v in parts[16:19]] + [parts[19]]
                if any(abs(v) > 36000 for v in motion[:2]) or motion[2] not in (0, 1) or not motion[3]:
                    raise ValueError('invalid motion sample')
            if values[0] < 0 or values[1] < 1 or fire not in (0, 1):
                raise ValueError('invalid sample')
            if parts[9] not in ('stand', 'crouch', 'prone') or not parts[10]:
                raise ValueError('invalid stance or class')
        except ValueError:
            rejected += 1
            continue
        writer.writerow([segment, *context, *values, parts[9], parts[10], fire, *extra, *motion, *metadata])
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
