# Advanced developer guide: private offline training

Normal players install the prelearned runtime and do not train their own bots. This source-only workflow is for experienced operators who deliberately collect and validate their own data. Keep datasets, checkpoints, split manifests, internal release bundles and raw logs private. See [public release review](RELEASE.md) before sharing any aggregate profile. Even aggregated preferences are not a formal anonymity guarantee.

## Getting started with your own private model

This is optional. Only use data you are authorised to collect and process. Use a separate private data directory, not the game installation or Git checkout.

1. Create a Python 3.10+ virtual environment on a development workstation. Install PyTorch for your platform if training a neural model. No PyTorch is installed on the game server.
2. Enable human telemetry for an explicitly approved collection session: `bots_telemetry 1`, `bots_telemetry_extended 1`, `bots_telemetry_ms 250`. Keep baseline and learned bot records in distinct archive directories. Collect multiple independent matches across the maps and game modes of interest.
3. Run the collector against the actual console log (see below), then freeze a copy of the human archives before building a dataset.
4. Train an initial private model and export it. Example commands from the repository root using a private data folder outside the checkout:

```sh
python tools/telemetry/dataset.py /path/to/frozen-human /path/to/private/dataset-v1
python tools/telemetry/train_model.py /path/to/private/dataset-v1 /path/to/private/models/v1 --epochs 20
python tools/telemetry/export_model.py /path/to/private/models/v1/model.pt /path/to/private/dataset-v1 /path/to/private/models/v1/profiles
```

An initial export may fail if there are too few eligible samples or independent matches. Do not bypass its sample/group requirements. Retain the exact training/evaluation dataset with the reference checkpoint. This initial export is not a public-release candidate; follow the controlled private deployment instructions in [policy export](../tools/telemetry/MODEL_EXPORT.md).

For a subsequent candidate, collect additional human matches and build a new dataset, then:

```sh
python tools/telemetry/prepare_training.py /path/to/private/dataset-v2 /path/to/private/dataset-v1 /path/to/private/dataset-v2-balanced
python tools/telemetry/candidate.py /path/to/private/dataset-v2-balanced /path/to/private/models/v1/model.pt /path/to/private/models/v2 --device auto
python tools/telemetry/release_candidate.py /path/to/private/models/v2 /path/to/private/v2-policy.zip
```

Review the comparison, exact split provenance and exported profiles. A recommendation only permits a controlled live trial. Compare actual bot gameplay, server cost and stability against the reference before approving a public package. Never distribute the private training bundle, model or dataset.

## Current policy workflow

Use the [dataset guide](../tools/telemetry/DATASET.md), [model exporter](../tools/telemetry/MODEL_EXPORT.md) and [policy diagnostics](../tools/telemetry/POLICY_DIAGNOSTICS.md). Train on human-only samples; keep baseline and model-version cohorts separate. To evaluate a candidate against a previous checkpoint, use a new held-out split via `prepare_training.py`, then `candidate.py` and `release_candidate.py`. The offline recommendation is not a live performance guarantee. Consult each command's `--help`. No checkpoints or training data ship with the runtime. The statistical route/combat pipeline below remains available separately.

## Telemetry and learning

Telemetry is optional. The collector and most analysis tools use the Python standard library on Windows and Linux. Use Python 3.10+ for the complete development toolchain; PyTorch is required for neural-network training and Pillow for image conversion/calibration.

### Player telemetry (schema 1 compatibility)

Disabled by default. Set `bots_telemetry 1` to collect human gameplay samples in the server console; `bots_telemetry_ms` defaults to 1000 and is clamped to 500–5000 ms (200–5000 ms with schema 3 enabled). Notify players before enabling and restrict access to logs. Use a short retention period. Samples are pseudonymous, not guaranteed anonymous: a map-local connection number links observations. No names, GUIDs, IP addresses or chat are emitted by this collector. Other server logs may contain those details.

Legacy schema 1 records: `BWTELEMETRY|1|start|map|gametype` and `BWTELEMETRY|1|sample|time_ms|connection_id|x|y|z|vx|vy|vz|stance|weapon_class|recent_fire`. Positions and velocities are integer game units. Recent fire is the existing one-second firing flag, not an exact shot count. No waypoint lookup, traces or inference are performed. Map changes or re-enabling produce a start marker. IDs are map-local and must not be joined across sessions. Export one server log at a time with `python tools/telemetry/export.py input.log output.csv`. Sample collection itself does not change live behaviour. Runtime validation required.

### Extended telemetry and retention (schema 2)

Schema 2 extends schema 1 with a spawn counter, ADS percentage, grounded flag and health to samples. The exporter accepts both schemas. A grounded flag is not a jump event; health samples are not damage events. Spawn counters may start at zero if a spawn notification was missed.

Use a dedicated archive directory for completed CSV gzip files only. Export to a temporary CSV, check accepted/rejected counts, then compress and move the completed archive into that directory. Preview cleanup with `python3 tools/telemetry/cleanup.py /var/lib/bw-telemetry/archives`; add `--apply` to delete expired or oldest over-budget archives. Schedule hourly with cron. Default retention is 30 days and 1024 MiB of completed archives. Active logs and raw files are never deleted by this tool. Configure Docker log rotation separately (json-file max-size 20m, max-file 5; container recreation required). Rotation can discard unexported data; export frequently. No automatic in-game disk monitoring or collection pause is implemented.

### Portable telemetry pipeline

Python 3.9+; no Docker or third-party packages required. Enable telemetry and configure your server to retain console output in a readable log containing `BWTELEMETRY` records. Verify that the chosen game log actually contains those records; some installations require console redirection instead.

Run periodically (Windows Task Scheduler or Linux cron):

```sh
python tools/telemetry/pipeline.py /path/to/console.log /path/to/telemetry/server1
```

Use a separate output directory per server and log source. Each invocation reads up to 4 MiB of complete lines, remembers its byte offset and map context, and writes compressed CSV archives. Repeated invocations on an unchanged log do not re-export samples. Defaults: 30 days, 1024 MiB compressed archives, 512 MiB minimum free space. Override with `--days`, `--max-mib`, `--min-free-mib`, `--batch-mib`. Schedule frequently enough to keep up with input. On Docker, redirect console output into a managed file or use the existing exporter on separately captured logs. Do not repeatedly append overlapping `docker logs --since` output.

The collector never deletes source logs. Configure rotation separately, and retain rotated files until collected. Rotation between invocations can lose unread records; replaying overlapping files can duplicate records. The free-space guard pauses exporting, not in-game logging. Archive retention is enforced after each successful batch and before reading. A stale `.collector.lock` directory may be removed manually only after verifying no collector is running. Keep the output directory private and outside the game installation. Inform players about telemetry and retention.

### Offline telemetry analysis

Run with Python 3.9+ against one server's pipeline archive directory:

```sh
python tools/telemetry/analyze.py /path/to/server/archives scriptdata/waypoints report.json
```

The report contains per-map and game-mode movement speed, stance, weapon class,
recent firing counts, waypoint matching and observed directed adjacent-edge counts.
Only schema-2 samples with matching life counters and consecutive observations
within 2500 ms are used for routes. Nearest-waypoint matching uses a 128-unit
3D radius by default (`--radius`, `--max-gap-ms` override these limits).
These are approximate observations, not validated player routes or trained weights.
Run separately for each server; do not merge archive directories. Missing or invalid
waypoint graphs are excluded from route analysis. The output report is overwritten
atomically on each run, so repeated analysis does not accumulate report files.
Existing archive retention remains managed by the telemetry pipeline. Run analysis
when the collector is idle to avoid concurrent archive deletion.

### Offline statistical training

After generating an analysis report, run:

```sh
python tools/telemetry/train.py report.json scriptdata/waypoints models
```

Requires Python 3.9+ and no external dependencies. Windows and Linux use the same arguments. Models contain aggregate stance, weapon usage, movement speed, firing rates and smoothed directed waypoint transition probabilities per map and game mode. Route distributions require 20 observed departures per node; profiles require 500 samples by default. Graph SHA-256 identifies the waypoint file used for training. The optional deployment step below converts route and combat profiles into game-readable files. Aggregate weapon usage is distinct from weapon-conditioned combat statistics.

Options: `--min-samples`, `--min-transitions`, `--keep` (default 5), `--max-mib` (default 64). Use a dedicated model directory. Successful publication atomically writes a versioned JSON model and prunes older matching model files. Insufficient data leaves existing models unchanged. A stale `.train.lock` after an interrupted process must be removed manually after verifying no trainer is running. Source reports and logs are never deleted by this tool. Do not train concurrently with waypoint editing.

### Optional learned routes

Export a trained model against the exact waypoint CSVs used for training:

`python tools/telemetry/deploy.py models/model-EXAMPLE.json scriptdata/waypoints scriptdata/learned`

Copy the generated `scriptdata/learned` files to the server's scriptdata directory. Set `bots_learned_routes 1` and `bots_learned_influence 20` before map load. Influence is a percentage (0–50); less popular edges receive up to that much additional base cost. Greedy paths are unchanged. Missing or rejected profiles use standard navigation. Disable with `bots_learned_routes 0`; enabling requires a map reload. Export checks the full CSV SHA-256; runtime checks node count, exported edge connectivity and endpoint coordinates, not the full hash. Export at most 512 penalties per profile. Files are overwritten per map/mode; remove obsolete profiles manually. Only install trusted generated files. No Python is needed on the game server.

### Optional learned combat stance

Re-run analyze.py, train.py and deploy.py on existing telemetry. The model records stance, speed and ADS by weapon class during recent firing (a combat proxy). At least 100 firing samples per class are required. Only crouch preference affects gameplay; ADS, speed and prone statistics are informational. Enable `bots_learned_combat 1` before a map reload and set `bots_learned_combat_influence 20` (0–50). Missing profiles preserve existing behaviour. Profiles are overwritten per map/mode; remove obsolete map/mode files manually. No Python or Docker is required on the game server.

### Observed combat outcomes

The existing analysis and training commands now include weapon-class and stance/movement groups for consecutive firing observations. Only same-life intervals within the configured observation gap are used. Groups with at least 100 intervals are included in models. Health loss is a net sampled health change, not confirmed damage; deaths, healing between samples, opponent distance and damage dealt cannot be inferred reliably. Movement is displacement, not retreat intent. These statistics are diagnostic only and do not alter live bots. Existing retention limits apply; no additional raw logs are created.
