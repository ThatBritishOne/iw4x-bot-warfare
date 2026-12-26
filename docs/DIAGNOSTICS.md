# Diagnostics and local benchmarking

## Live dashboard

The existing dashboard now groups recorded bot behaviour by personality and difficulty. Numbers are time-weighted within valid same-life transitions, not counts of unique bots. Use Replay explorer to select an individual match-local telemetry ID. Older captures lacking profile fields still load; unavailable observations do not become zero.

## Decision replay (private, opt-in)

On a private test match, enable `bots_telemetry "1"`, `bots_telemetry_baseline "1"` and `bots_telemetry_extended "1"`. Check recent BWBASELINE/BWLEARNED sample lines: field after match time is the connection ID. In the console or config set `bots_trace_id` to that bot's numeric ID. Default 0 disables tracing; IDs can change at map load. Choose the ID only after match start and turn tracing off when finished.

One selected bot gets at most one BWTRACE record per existing one-second bot sample. It records effective horizontal scan cone and range (if available), pose, current target state, visible-duration counter, attack button, streaks, air threat, roof trace, shelter hold and navigation goal. It never logs hidden opponent coordinates. It makes an additional roof trace only for the selected bot. The cone is not a visibility guarantee; walls, smoke, vertical geometry and attention still matter. The counter is not exact detection-to-shot latency. Actual reaction time requires high-frequency controlled measurement; don't infer it from one-second samples.

Capture a private console log while tracing, then run:

```bash
python tools/telemetry/decision_report.py console_mp.log reports/decisions.html --minimaps minimaps
```

Create the reports folder first. Open the offline HTML locally. Only the newest 1,800 valid observations are retained by default (max 10,000); calibrated backgrounds are optional. The existing collectors ignore BWTRACE by design. Retain short private captures, delete them after analysis, and do not enable the trace continuously on a public server. No raw trace endpoint is added to the public dashboard.

## Air and streak context

`bots_telemetry_context "1"` enables the separate human context collector documented in [situational intelligence context](../tools/telemetry/PHASE12.md). Use `context.py` for stratified human roof, stance, ADS and movement summaries. Decision reports provide corresponding **sampled bot** air/roof/hold states, own streak and visible opponent streak. Don't equate these samples with causal improvement. The existing `bots_diag_summary "1"` emits count summaries (including shelter selections) once per reporting window, rather than per event.

## Frame-time capture and screening

Export frame times from your local frame-time capture tool as a CSV with a single mandatory header `frame_ms`, one displayed frame duration in milliseconds per row. The project does not install a capture tool or automatically measure client FPS. On a dedicated server, capture client frame times separately and record server CPU/memory using your operating system or hosting panel. Record the full state and repeat according to [the release checklist](RELEASE.md).

```bash
python tools/performance/benchmark.py before.csv after.csv --before-log before.log --after-log after.log --strict
```

Outputs JSON with average FPS, slowest-one-percent mean FPS, 95th/99th percentile frame time, share of frames over 50 ms, relative changes, optional heartbeat and path counters, and regression flags. Default tolerance is 10% on frame metrics; durations must be within 10%. A screening pass does not prove performance equivalence. A capture without heartbeat records cannot establish absence of stalls. Use independent comparable repetitions; no client timing data has yet been collected here.

For local hosts with jitter, try reducing population and using the performance overlay (lower awareness quality and bounded tactical searches). Change one setting at a time. Do not claim it fixes jitter until comparative testing confirms it.

For an offline human/bot shelter comparison, add `--context /path/to/bm3-context` to the decision report command. It groups samples by map, mode, threat, Cold-Blooded and streak band. Match coverage and independent sample size still matter; a selected bot is not representative of an entire population.
