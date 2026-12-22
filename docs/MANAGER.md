# Bot Warfare Manager — Phase 15 foundation (experimental)

**Desktop and remote agent:** see [Manager desktop](MANAGER-DESKTOP.md).

**Update:** [Manager workflow](MANAGER-WORKFLOW.md) covers the new service installer, legacy archive imports, offline training jobs, release packaging and local management overview. The foundation descriptions below predate those additions; consult the workflow for current commands.

The ordinary game runtime remains standalone. No Python, service, account or machine learning dependency is required to play. The optional manager is a Python 3.9+ standard-library application built on the existing release and CSV export formats. Its shared local core is intended for the desktop client, HiveOps and IW4MAdmin integrations. This increment is a CLI and a localhost **read-only** status API, not the finished GUI, host agent or admin plugins.

## Quick start

Extract the Phase 15 source overlay into the existing modernisation checkout (keep `tools/telemetry`, `config`, and the runtime files). From the repository root, run:

```sh
python -m manager --help
python -m unittest manager.test_manager -v
python -m manager --data /path/to/private-manager-data setup --game /path/to/iw4x
python -m manager --data /path/to/private-manager-data status
```

On Windows, use `py` or the existing virtual environment's Python and Windows paths. The default data directory is `~/.bot-warfare-manager`; if supplied, `--data` precedes the subcommand. Use a separate directory for each server. The game directory must contain a real `userraw` directory. The manager data directory must be outside the game directory and not an ancestor of it. Create it under a private, writable location and run under the game service user, or an authorised account with the necessary file access. Do not expose the data directory via a web server. The CLI sets a restrictive umask on Unix; on Windows configure the data directory's ACL using your normal administrator tools.

Setup creates only `manager.json` in the private directory. It does not start a service or change game settings. The collector automatically selects the newest of `userraw/console_mp.log` and `userraw/logs/console_mp.log`. For a nonstandard path use `setup --log /path/to/console.log`. Setup refuses to overwrite existing configuration. The data directory may contain private telemetry and backups, so do not commit or distribute it.

## Install, configure and change model

Stop the game via your hosting panel or service manager before any file change. `--game-stopped` is an explicit operator confirmation, not a process check. The manager deliberately does not control Docker, RCON, Wine or HivePanel yet.

```sh
python -m manager --data /path/to/private-manager-data install bot-warfare-runtime.zip --game-stopped
python -m manager --data /path/to/private-manager-data configure --preset human-like --game-stopped
python -m manager --data /path/to/private-manager-data deploy v4-policy.zip --game-stopped
```

Only the supported loose runtime layout is installed. Existing custom waypoint CSVs are preserved. Runtime package hashes and policy release manifests are verified before game files are touched. Packages must be obtained from a trusted source: their embedded hashes do **not** authenticate the publisher and no signature infrastructure is present yet. Experimental override bundles are rejected. Old `*_policy.csv` profiles not in the new valid release are removed only after backup; unrelated routes and configuration files are preserved. Existing game file modes and Unix ownership are retained where supported. The manager cannot detect all alternate mods, loose-script conflicts or runtime architecture incompatibilities.

Deployments generate a unique policy experiment ID (e.g. `v4-18f221d0-r1234567890`) even when the checkpoint is unchanged. Managed preset changes and runtime installation rotate existing labelled policy IDs too. These are loaded via the existing GSC `bots_policy_id` and `bots_policy_diag` settings. Deployment uses 10% influence by default, with managed trial range 0–50. It does not silently enable telemetry, change server capacity, RCON, killstreaks, startup or game rules. Presets have the same documented changes as the Phase 13–14 config examples. A human-like preset is an overlay, not a clean reset. Enable learning collection only after informing players:

```sh
python -m manager --data /path/to/private-manager-data configure --enable-telemetry --game-stopped
```

Make sure the user's existing startup configuration executes `botwarfare.cfg` before loading a map, or use `exec botwarfare.cfg` for a private match before restarting it. The manager does not rewrite unknown server startup scripts. Restart the game manually and inspect the console for script compilation, policy load, map rotation and joins.

Each change returns a transaction ID. The manager keeps exact original file contents in `backups/<id>/files`, applies changes with atomic per-file replacements, and writes a recovery journal. Restore the latest transaction first:

```sh
python -m manager --data /path/to/private-manager-data rollback TRANSACTION_ID --game-stopped
```

Rollback refuses to overwrite manual edits made after deployment. If a process is interrupted, inspect `backups/*/transaction.json`; `pending` transactions must be recovered before starting new ones. Files added by the transaction are removed when rolling back; empty directories may remain. Backups are not automatically expired. Archive disk limits apply only to telemetry, not backups.

## One collector instead of three cron definitions

```sh
python -m manager --data /path/to/private-manager-data collect
python -m manager --data /path/to/private-manager-data run --interval 60
```

`collect` performs a bounded increment and exits; `run` repeats it in the foreground (Ctrl+C stops it). Both require Python only, not PyTorch. Setup does not register a scheduler yet. Use **one** long-running service, or one scheduler calling `collect`, never both for the same data. On Windows, the command can run in a console or a single Scheduled Task under the game account. On Linux a systemd service can use `WorkingDirectory=/path/to/checkout`, `User=<game-account>` and `ExecStart=/usr/bin/python3 -m manager --data /path/to/private-manager-data run`. Keep existing process limits, read access and service UID in mind. Service registration will be added to the installation UI in a later increment.

The manager reads the log once per batch. It reuses the existing human, baseline/learned and context CSV validators, with archive names compatible with dataset, replay and snapshot tools. It creates:

```
telemetry/human/archives/
telemetry/baseline/archives/
telemetry/context/archives/
telemetry/learned-<runtime-policy-id>-i<influence>/archives/
```

A learned stream needs a fresh valid matching `BWPOLICY|load|` marker and matching `BWLEARNED|...|start|` marker. Unlabelled, invalid, missing or mismatched policy starts count as `unattributed`, not a fabricated model. Prefixes supported are plain game messages and numeric timestamp prefixes. Baseline means the runtime emitted `BWBASELINE`; do not interpret it as proof of historically identical settings. Managed configuration/deployment generates distinct experiment IDs; manually changing behaviour DVARs while running can invalidate cohort assumptions. Stop the game and apply changes as managed transactions. Do not infer exact configuration provenance from an unmanaged policy label alone.

The initial collection begins at the end of the currently discovered log, so an existing installation is not silently reimported; it may need a map change for new start markers. `setup --from-start` is an explicit historical import for previously uncollected logs only. The collector tracks path, file identity, offset, anchor and generation; rotation can still lose records if the engine discards the previous log before collection. Do not append overlapping `docker logs` exports. A global manager lock prevents concurrent manager writes; if the process was hard-killed, check no other manager is running before removing `.manager.lock`. A retry after partial archive publication uses the same filenames. Archive retention is 30 days, total 1024 MiB, 512 MiB minimum free space, 4 MiB per batch; edit `manager.json` only while the manager is stopped. Rotated raw logs are never deleted by this tool.

### Existing ARN / IW4MAdmin installation migration

Do not point this tool at an existing legacy archive directory. Keep `/opt/bw-learning` and all historical human, V2, V3, Phase12, V4 and context cohorts intact. The new manager writes a separate directory. Before switching production, stop and drain old collectors, verify their checkpoints, and start the manager at the new live boundary; by default it skips historical bytes. Do not enable the manager collector simultaneously with the three existing cron jobs. Dashboard automatic discovery across legacy and managed archives is not included yet; for now use the existing dashboard for legacy cohorts and the manager status for the pilot. A legacy import and migration wizard will be built separately.

## Local integration API (v1)

```sh
python -m manager --data /path/to/private-manager-data serve --port 8766
```

The service binds only to IPv4 loopback. It creates a random bearer token in the private `api-token` file; never pass the token to the game console, public dashboard, repository or logs. Request `GET /api/v1/status` using `Authorization: Bearer <token>`. No CORS, public listener, remote mutation endpoint or arbitrary command endpoint is provided. Status includes runtime file presence (not proof of successful GSC compilation), last observed policy where available, active console path and age, latest batch counters, cumulative counters and archive counts/sizes. Status is read-only and does not scan the contents of every CSV. Running this API does not run the collector; use the foreground collector separately. Transport is plain HTTP on loopback only. Do not reverse proxy this prototype onto the internet.

### Integration contract roadmap

- HiveOps: use the same service contract, manage per-server registrations, install trained profiles and display aggregated status/analytics; reuse the HiveOps host agent where appropriate. Need the HiveOps source/API contract before implementing its extension.
- IW4MAdmin: thin C# adapter using supported plugin interfaces, cancellation-aware bounded async requests, no ML or expensive scans on its event path. No mutation by remote commands until permissions, audit logging, transport authentication and idempotency are implemented. Build/test against the target IW4MAdmin versions.
- Standalone desktop: [Phase 15G–H preview](MANAGER-DESKTOP.md) uses the same core. Windows packaging without requiring Python, scheduling UI and broader recovery controls remain future work.
- The [remote agent preview](MANAGER-DESKTOP.md) supports one workspace over SSH forwarding. Future remote API: per-server scoped credentials, TLS or authenticated local IPC, explicit change plans, transaction IDs, approval of disruptive actions, audit trail, retries and bounded jobs. No arbitrary shell execution. Host agents only operate on registered game roots. RCON does not provide a general-purpose filesystem deployment interface.
- Reuse existing training functions (`prepare_training`, `candidate`, `release_candidate`) and dashboard rather than changing model semantics. Keep training separate from live game-server CPU. No automatic live promotion based solely on prediction loss.

## Validation

Run `python -m unittest manager.test_manager -v` from the checkout. Tests include verified runtime install, preservation of custom waypoints and configs, release hashes, ZIP traversal rejection, transaction recovery and conflict refusal, separate model/influence cohorts, missing markers, log rotation/path migration, archive retry and authenticated loopback API. The test suite uses temporary game roots, not a running IW4x process. This increment has not been tested on the live VPS, Windows, or with real HiveOps/IW4MAdmin plugin binaries. Do not replace BM3's current collectors until an isolated pilot is verified.
