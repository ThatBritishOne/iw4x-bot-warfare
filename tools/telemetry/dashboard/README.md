# Private behaviour evaluation dashboard

A developer-only Python 3.9+ diagnostic web service retained for offline evaluation and existing test-server workflows. It is not a supported player-facing management application; future central management and analytics belong in HiveOps. No PyTorch, Node, database, Docker,
CDN, or pip installation is required at runtime. It reads existing immutable
gzip telemetry archives in place and does not modify them, change GSC, restart
the game, alter collectors, or train models.

## Run from the repository root

Linux example:

```sh
python3 tools/telemetry/dashboard/server.py \
  --human /path/to/human \
  --before /path/to/baseline \
  --after /path/to/learned \
  --minimaps /path/to/minimaps \
  --log /path/to/console_mp.log \
  --model-dir /path/to/model \
  --port 8765
```

Windows PowerShell example using existing snapshots:

```powershell
.\.venv\Scripts\python.exe tools/telemetry/dashboard/server.py --human replay-data-v2/human --before replay-data-v2/baseline --after replay-data-v2/learned --minimaps minimaps --model-dir models/v2
```

Open http://127.0.0.1:8765. Each cohort input accepts a collector root
containing `archives/`, the archives folder itself, or a flat directory of
recognised `*.csv.gz` files. Windows snapshots must be refreshed externally
to receive new server data. For genuinely live data, run on the collector
host and connect through SSH port forwarding using the same local and
remote port:

```sh
ssh -N -L 8765:127.0.0.1:8765 user@your-server
```

No firewall port needs opening, no reverse proxy is necessary. The service
binds only to the IPv4 loopback interface and rejects foreign Host/Origin
headers. It is not a public multi-user application and has no application
login. Do not expose it through a public reverse proxy. Run under an account
which has read permission for the selected archives and optional sources.
Avoid running a long-lived web process as root; when archives are restricted
to root, use a dedicated read-only service account with an appropriately
permissioned collector or private snapshot directory. A temporary local
test under the current collector owner is possible. The service never
changes file permissions.

## Optional inputs

- `--minimaps`: privately supply existing user-extracted minimap PNG/JPG
  images plus matching calibration JSON files (`mp_terminal.json`, etc.).
  Reuses the existing `world_to_pixel`, width, height, image and validated
  fields. Uncalibrated, invalid or missing images use a world-coordinate
  grid rather than guessing alignment. No game assets are included.
- `--log`: Phase 11H policy diagnostics, parsed by the existing
  `tools/telemetry/policy_report.py` if installed. Only the last 4 MiB is
  examined, no raw log exposed. Totals are recent-window diagnostic counts.
- `--model-dir`: model folder containing `metrics.json` from the existing
  trainer. Only metrics are needed, not model.pt. Keep model files and
  minimaps out of Git.
- `--interval`: server refresh seconds (default 60; 15–3600).
- `--max-archives`: per-cohort indexing window (default 2000, maximum
  20000). Once reached, the window rebuilds with 20% headroom to avoid
  rebuilding at every append. The UI explicitly reports when only a
  recent window is indexed. It does not delete older archives. This is
  a live exploration window, not a substitute for full offline training
  reports.

## Maps, replay and metrics

All three cohorts use a common map transform and occupancy scale.
Occupancy is time-weighted in 128-unit cells. Raw sample counts are not
observed seconds. Valid transitions require the same generation, match
segment, connection ID and life, a positive gap of at most 1500 ms, and
movement no faster than 1000 units/s, matching the offline dataset logic.
Floors overlap. Legacy observations without life IDs cannot contribute
transitions. The most recent 1500 observations per cohort/map/mode are
retained in memory for playback, with no interpolated paths across
discontinuities. Playback freezes the selected clip until reopened,
changed or manually refreshed; heatmaps continue updating.

Similarity uses distribution overlap (0–100) at the **map/mode** level.
It is descriptive only, not a model accuracy or probability of being human.
At least two match groups and 30 seconds of valid exposure in both cohorts
are required per metric (group count applies to the map/mode, not specific
metrics). Weapon, skill, player count and other confounders are not
controlled here; use the separate offline similarity tool for weapon-stratified
comparisons. No reaction-time metric is fabricated from 1 Hz observations.

## Performance and operations

Normal refreshes process only new recognised archives, in a background
thread. Retention removing indexed archives or existing files changing
causes a rebuild. A bounded index retains only aggregate maps, a capped
previous-observation cache, and recent clips, not the entire raw dataset.
Each archive is read fully before applying it so corrupt gzip archives
cannot partially contribute. Oversized (>100,000 rows) and unreadable
archives are counted and skipped. There are defensive map/mode and spatial
cell limits. Unexpected processing failures retain the last complete
snapshot and retry. At startup indexing may take several minutes on large
archives; avoid overly short refresh intervals on a busy shared VPS.
Nothing is persisted by the service and there is no access-log spam.
Collector retention remains responsible for archive storage; log rotation
is a separate concern. Resource status shows host disk/load/memory where
available, not Docker container-specific metrics.

## Tests

From `tools/telemetry/dashboard`:

```sh
python3 -m unittest -v test_dashboard
```

This validates incremental indexing, automatic learned cohort arrival,
retention/rebuild, bounded windows, corrupt archives, transition boundaries,
cohort separation, similarity thresholds, map calibration validation, and
HTTP access restrictions. The UI uses modern browser APIs; use a recent
Chrome, Edge or Firefox. No GSC or game server changes are required.
