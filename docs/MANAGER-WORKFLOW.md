# Manager workflow (Phase 15C–15F preview)

For the later desktop and remote-agent preview, see [Manager desktop](MANAGER-DESKTOP.md).

This source overlay builds on the Phase 15 foundation. It does not change GSC or the standalone runtime. All commands use the same private manager data directory. The CLI can manage a real game or an offline training workspace. Python 3.9+; PyTorch is required only on the training workstation. Training requires the exact trusted reference model and the dataset used for its training/evaluation; the model weights alone are not enough.

## Existing installation: safe migration

Do not run two collectors against the same live console. The manager cannot discover arbitrary cron jobs, and does not disable them automatically. Historical archive files are never modified or deleted by import. Legacy copies are separate from automatic live retention. Imports preserve original filenames and gzip contents because generation/segment identities underpin independent holdout tests. Do not import overlapping log history that was re-exported under different archive identities. Identical same-name files are deduplicated; identity conflicts are rejected.

1. Keep the existing collectors running until ready to switch. For a dry run, register the existing game with `setup --game /path/to/game` and use `status` only.
2. Stop the game at a maintenance boundary, disable the old collector schedules, wait for any running invocations to exit, and drain the remaining console with the old collector. Verify old archive counts/checkpoints. Keep the old cron definitions in a private backup.
3. Copy frozen historical cohorts with `import-legacy SOURCE COHORT --frozen`. Supported cohort names are `human`, `baseline`, `context`, and `learned-LABEL` (1–40 characters overall). Source can be the archive directory itself or its parent. Repeat imports append new archive identities without replacing existing ones; identical entries deduplicate. A partially published repeated import can be retried. The label is operator-supplied provenance, not independently verified model identity.
4. With the game still stopped, run `collect` once to adopt the end of the existing console. **Do not use --from-start** on a log already archived by the old collectors. If the console does not exist yet, start the service before the game and explicitly configure an appropriate fresh-log import strategy; otherwise the first read starts at EOF. When restarting ensure fresh map-start and policy-load markers are emitted so no match is silently mislabeled.
5. Start one new collector (below), restart the game, check status and compare the archive counts. Keep the old dashboard configured for its historical data until you verify the replacement analytics.

Example on BM3 from the checkout, using a separate private manager data directory:

```sh
CELL=/var/lib/hivepanel/cells/885e233e-cbd8-4fb0-bf98-ad5a6593cc11
python3 -m manager --data /opt/bw-learning/manager-bm3 setup --game "$CELL"
python3 -m manager --data /opt/bw-learning/manager-bm3 status
# Do not collect yet while old jobs are active.
```

The legacy sources are `/opt/bw-learning/bm3` (human), `bm3-baseline`, `bm3-learned` (V2), `bm3-learned-v3`, `bm3-phase12`, `bm3-learned-v4`, and `bm3-context`. Use a distinct learned label for each, e.g. learned-v4. Do not import an archive while that historical source is actively changing. New managed archive names include the policy experiment and influence.

## Continuous collection on Linux

Run as a non-root account with read access to the active console and private write access to the manager data. For a Linux desktop or user session:

```sh
python -m manager --data /path/to/data service plan
python -m manager --data /path/to/data service install --legacy-disabled
python -m manager --data /path/to/data service status
python -m manager --data /path/to/data service remove
```

A systemd user service starts for that user; persistent startup outside login requires the host administrator's user-service configuration. For dedicated Linux hosts, an administrator can add `--system-user ACCOUNT` to each service command. The selected account must exist, be non-root, and own both the data directory and manager.json. The account must also be able to read the checkout and console; verify ACLs and parent directory traversal before installing. The system unit is enabled for boot. `service plan` prints the exact unit without installing it. Registration uses a unique name per manager root and refuses to overwrite a changed unit. Remove with the same account/scope and unchanged checkout. This does not edit Docker, HivePanel, or any existing cron jobs. Service registration has unit-generation tests, but has not been tested in a real systemd session.

Windows: run `python -m manager --data PATH run` in a console or register that command as one Scheduled Task under the local game account. Automatic Windows registration is not included yet. Use only one service/scheduler per game. Private data and backups must remain writable only by the trusted account. New legacy imports and training jobs may use significant disk space; they are not subject to live archive pruning.

## Offline training: one command to prepare, train and evaluate

On the Windows training workstation, from the checkout:

```powershell
$Data = "$env:USERPROFILE\.bot-warfare-training"
$Py = ".\.venv\Scripts\python.exe"
& $Py -m manager --data $Data setup --offline-workspace
& $Py -m manager --data $Data import-legacy replay-data-v4/human human --frozen
& $Py -m manager --data $Data train v5 --reference models/v4/model.pt --reference-data dataset-v4-balanced --offline --device auto
& $Py -m manager --data $Data history
```

Example names are placeholders for the actual immutable data used by V4. Do not substitute a newer rebuilt dataset for the reference dataset. The reference checkpoint must be trusted. The trainer is the existing candidate pipeline, not a new network. A unique job freezes the human archive inventory, builds the transition dataset, prepares match-grouped splits, trains and compares on unseen reference groups, and writes outputs under `jobs/v5` and `models/v5`. A separate training lock prevents two simultaneous managed jobs. Foreground training does not lock the collector. Failure is recorded in job.json; see training.log for details. Hard termination can leave a running job record and stale .training.lock; verify no job/child process remains before manually clearing the lock. Start a new version after any failed job. No game or bot settings are changed by training.

After confirming the candidate passed:

```powershell
& $Py -m manager --data $Data release v5
```

This writes `$Data/releases/v5.zip`. It reuses the existing release gate and validates the package. It never deploys automatically, even if the model passes offline evaluation. Transfer only the release ZIP to the game host. On the game host, stop the game and use the existing `deploy PACKAGE --game-stopped` command. Its backup and rollback workflow remains unchanged. The manager keeps job output, checkpoint and reference hashes, job state, and deployment history. An offline improvement is not proof of in-game improvement.

## Local management interface

```powershell
& $Py -m manager --data $Data serve
```

Open http://127.0.0.1:8766 and paste the token from the local private `api-token` file. The browser view refreshes every 15 seconds and shows collection status, imported cohort counts, job state/results, package names and deployment transactions. It is read-only and loopback-only, with no credential stored by the page. Do not expose this service through a public reverse proxy. Existing status API stays backward compatible; authenticated GET /api/v1/history is new.

For per-map comparisons including minimaps and the existing before/after reports:

```powershell
& $Py -m manager --data $Data analytics --minimaps minimaps
```

Open http://127.0.0.1:8765. The manager merges a private snapshot of imported and managed archives, deduplicating exact names/hashes, and launches the existing analytics dashboard. If more than four learned cohorts exist, specify up to four `--cohort learned-LABEL` options. The analytics view uses frozen archive copies for reproducibility; restart to refresh. The separate live dashboard is not changed by this release. Archive snapshots are bounded to 512 MiB per cohort and may need additional free disk space. Model metrics/history are available from the manager interface; visual model histories in the old dashboard still use its own arguments.

## What is not yet implemented

Desktop setup, an SSH-forwarded agent and human archive transfer are now available as a preview; see [desktop and remote agent](MANAGER-DESKTOP.md). Windows automatic scheduling, unattended retraining, automatic model promotion, fully unified live analytics, and actual HiveOps/IW4MAdmin plugins remain future work. No live server configuration has been changed. Run `python -m unittest manager.test_manager manager.test_lifecycle -v` or the release checks. PyTorch and real game tests must run on a suitable machine.
