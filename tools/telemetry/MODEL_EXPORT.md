# Advanced offline policy integration

Experimental developer workflow. Public prelearned packages enable the policy by default only when the packaged marker is present; private trials require explicit configuration. Export only from a human training dataset. Each profile requires 100 eligible samples and two independent match groups. The exporter reports counts if none qualify. Current eligibility: recent fire, grounded, non-prone, 200–500 ms transitions. The speed output is a combat movement proxy, not a measured sprint probability; turning is a conservative cap modifier, ADS a bounded hold-duration modifier. No direct neural inference or firing control. Existing route selection and mandatory stances remain authoritative.

## Export

Train against a fresh human dataset with `train_model.py`, then run:

```
python tools/telemetry/export_model.py models/v2/model.pt dataset-v2 models/v2/profiles
```

The BWPOLICY1 files contain weapon class, crouch probability, speed proxy, ADS fraction, turn magnitude proxy and standing probability (reserved). All values are integer 0–100. Fallback: map/mode/class, mode/class, class, global, conventional AI. No trailing newline is required. Copy only the `*_policy.csv` files to `userraw/scriptdata/learned/` (or the scriptdata directory used by your server's file builtins). Keep the manifest and checkpoint offline. Remove stale policy files before deploying a new complete profile set. Do not commit private telemetry or checkpoints.

## Controlled deployment

Keep `bots_learned_policy 0` during baseline collection. Once baseline is complete, back up the three modified GSC files and configuration, install the new scripts, then restart with:

```
set bots_learned_policy 1
set bots_learned_policy_influence 10
set bots_learned_routes 0
set bots_learned_combat 0
set bots_human_perception 1
set bots_telemetry 1
set bots_telemetry_baseline 1
```

Influence 1–50; 0 or out-of-range falls back. Profiles loaded once per map. Do not change configuration mid-match. Learned telemetry denotes the experimental configuration, not proof of a successful policy lookup. Preserve the exact configuration, profile manifest and server revision with each experiment. Legacy learned flags also classify bot telemetry as experimental. Baseline and learned samples both use 1 Hz nominal sampling. Existing human collection remains separate.

```
python3 tools/telemetry/pipeline.py /path/to/console_mp.log /path/to/private/learned-cohort --learned
python3 tools/telemetry/dataset.py /path/to/private/learned-cohort/archives /opt/bw-learning/learned --cohort learned
```

Use a separate cron job/output directory, never reuse baseline storage. Copy dataset to PC and render `python tools/telemetry/visualize.py dataset-v2 analytics.html --before baseline --after learned --minimaps minimaps`.

Rollback: set `bots_learned_policy 0` and restart; restore backed-up scripts if compilation fails. Verify console errors, BWDIAG, BWPERF, CPU/memory and sample counts before longer testing. GSC compilation and live testing are required. This is not a validated human similarity improvement; sprint/ADS/turn proxies require evaluation and exact sprint telemetry remains unavailable.
