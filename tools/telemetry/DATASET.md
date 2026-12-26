# Offline behaviour dataset

Python 3.9+, standard library only. Run `python3 tools/telemetry/dataset.py ARCHIVES OUTPUT` on a stable snapshot of the archive directory. Output contains train.jsonl, validation.jsonl, test.jsonl and report.json. Use a private output directory. Each example contains the previous observation and next-observation targets, with the actual interval in milliseconds. Angles are centidegrees in source data; rates are degrees per second. Missing fields remain JSON null. Schema 1 rows are counted but excluded from transitions because life identity is unavailable. Schema 2 supports non-angular targets. Match segments are assigned deterministically to an approximate 80/10/10 split; small collections may have empty splits. This does not guarantee separation by human identity or server session. Use masks for missing targets, and do not feed identifiers or future observations into the model. The next stage must select features and normalise using training data only. No game scripts or existing collector files are changed. This is a one-step dataset, not a recurrent sequence trainer; angular acceleration and longer windows are deferred. No enemy visibility or reaction ground truth is available. Run tests with `python3 -m unittest discover -s tools/telemetry -p test_dataset.py`.

## Baseline bot comparisons

Set `bots_telemetry 1` and `bots_telemetry_baseline 1` (default 0).
Bot samples use `BWBASELINE` instead of `BWTELEMETRY`, at most once per
second per living bot. The human sampling interval is unchanged. Samples
include observed movement, view angles, stance, ADS, firing, weapon,
personality ID and skill base (-1 if unavailable). This does not record
internal tactical decisions or exact sprint/reload state.

Use a separate collector directory and checkpoint:

```
python tools/telemetry/pipeline.py console_mp.log bw-baseline --baseline
python tools/telemetry/dataset.py bw-baseline/archives baseline --cohort baseline
python tools/telemetry/visualize.py dataset analytics.html --before baseline --minimaps minimaps
```

Do not pass baseline archives to the legacy route/combat trainers. The
behaviour dataset builder filters cohorts and the model trainer rejects
baseline dataset reports. Keep configuration and code revision fixed while
collecting a baseline; record them separately. Disable baseline collection
before enabling learned behaviour. See [policy integration](MODEL_EXPORT.md) for subsequent controlled learned trials.
