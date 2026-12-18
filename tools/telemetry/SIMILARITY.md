# Phase 11G — descriptive similarity

Build baseline dataset from replay-data/baseline with dataset.py and --cohort baseline. Run:

    python tools/telemetry/similarity.py dataset similarity.html --before baseline

Add --after learned once a learned dataset exists. Output HTML and JSON. Links to existing analytics.html and replay.html assume sibling files. Keep outputs private and gitignored.

Scores are histogram overlap, matched by map, game mode and weapon class, weighted by observed interval duration. Missing values are excluded. Minimum exposure defaults to 30 seconds and two match groups per metric per cohort. No aggregate score is reported. Coverage collapses floors; firing flags and instantaneous states can be affected by sampling cadence. Time weighting does not remove sampling bias. Turning comparisons are deferred until comparable cadence is available. Use --test-only for held-out split analysis, which may have insufficient groups. All-split results are descriptive, not independent model validation. No causal claims or statistical confidence intervals. Compare equivalent server configurations and preserve baseline snapshots.
