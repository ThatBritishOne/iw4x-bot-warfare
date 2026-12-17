# Offline replay

Use raw compressed CSV archives, not training JSONL: the latter does not retain participant IDs. Each recording is a collector generation and map segment, not necessarily an entire match. Cohorts are separate recordings; do not assume their clocks are synchronised.

From the repository root on Windows:

```powershell
.\.venv\Scripts\python.exe tools/telemetry/replay.py replay-data/human replay.html --before replay-data/baseline --minimaps minimaps --model models/v1/model.pt
Invoke-Item replay.html
```

Omit `--before`, `--after`, or `--model` if unavailable. The checkpoint uses the existing train_model.py architecture and is loaded with weights_only=True. Prediction uses current observations and a fixed 250 ms horizon; it is not a rollout or the distilled runtime policy. Older samples without yaw cannot show model projections. The dashed green line is predicted velocity projected for 250 ms, not a collision-checked route. Binary outputs are probabilities; ADS and velocities are raw regression outputs. Calibration is provisional. Playback uses last observed positions (up to 1.5 seconds), not interpolated movement; trails break at respawns and large gaps. No team or visibility inference. Keep generated HTML private: it embeds raw pseudonymous telemetry. Default limit is 250,000 samples per cohort; use smaller snapshots for browser responsiveness. Ignore /replay-data/ and /replay.html in Git.
