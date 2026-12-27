# Beta release gates

Release after validation, not simply when feature development is complete. The package and CI are candidate tooling; they do not certify an actual release.

## Compatibility and behaviour

- [ ] Target IW4x build compiles and runs all scripts, including opt-in trace and situational intelligence.
- [ ] Windows local private and LAN matches (second client joins).
- [ ] Windows dedicated and Linux/Wine dedicated (with and without a container).
- [ ] IW4MAdmin commands, current game log path and chat work.
- [ ] Match rotation, disconnect/rejoin, bot spawn/death and objectives operate correctly.
- [ ] Named assignments persist; perception, shelter and streak decisions exercise both low and high difficulty.
- [ ] Fresh install uses perception/fairness/awareness without configuration; explicit compatibility settings still work. Test occlusion before and after first sight, cover transitions, weapon switches at range boundaries, recoil and sustained firing on the target IW4x build. Distinguish engine bullet penetration from hidden-target tracking.
- [ ] Disable the optional features and validate the compatibility preset and rollback.

## Benchmark matrix

Compare the original and modernised versions with the same engine build, machine, graphics options, map, mode, bot skill, population and match rules. Record revision, profile, telemetry state, elapsed time, player count and workload. Capture at least three comparable runs per scenario, excluding a fixed warm-up period. Test 6, 12 and 17 bots where slots permit, both quiet and busy maps, local and LAN hosts, and dedicated servers. Measure CPU per process, RSS, frame-time percentiles and 1% lows, heartbeat drift, stalls and A* diagnostics. Log subjective delayed spawn or rubber-banding incidents and attempt reproduction. Keep trace off during comparative benchmarks; measure its additional cost separately.

Use the portable benchmark script for matched frame-time screening; keep raw captures private and review repeated results. Establish baseline measurements first; no unmeasured claims of lower latency or FPS improvement.

- [ ] No unexplained material regression in repeated benchmark captures.
- [ ] 72-hour dedicated soak with routine map rotations, no unexplained crashes, script errors or sustained memory growth.
- [ ] Local/private and LAN gameplay verified by testers.

## Packaging and publication

- [ ] Run Python/JS tests and GSC parser CI. The parser uses the inherited IW5 parse check; it does not replace IW4x runtime testing.
- [ ] Verify runtime ZIP manifest and inspect package layout against a clean install.
- [ ] Verify an upgrade preserves server settings, custom waypoints and optional learning profiles.
- [ ] Inspect package for credentials, private data, local textures and generated outputs; none should be included.
- [ ] Confirm upstream redistribution terms for code/waypoints, retain original notices, and resolve any missing licence before publication. Credits alone are not a verified licence.
- [ ] Publish a clearly labelled prerelease with compatibility notes and known issues; stable release follows community testing.

## Public prelearned package (maintainer only)

The public ZIP contains only approved runtime files and, when explicitly selected, canonical BWPOLICY1 CSVs with known map/mode and weapon-class categories and five bounded integer preferences. No checkpoints, telemetry, internal release.json, training metrics, match IDs, console logs, minimaps, source archives, or operator workspaces are copied. The public version label is independent of the checkpoint hash.

Before packaging:
- Review training consent, provenance and distribution permissions. The original exporter requires at least 100 samples and two match groups per row. The public review tool imposes a stricter minimum of 500 samples and five match groups; stricter thresholds are optional. These counts do not establish the number of distinct players or formal anonymity. If provenance is uncertain or a profile is dominated by one person, exclude the relevant data and re-export before review.
- Create a new reviewed variant from the verified candidate directory and its original private release bundle. The tool drops unsupported rows, drops empty files, requires the global all-class fallback and creates a distinct content-derived policy ID. It neither retrains nor deploys anything. The original bundle remains untouched. The private review report includes support counts and source hashes; never distribute it.
- Test the exact reviewed variant in-game and keep its telemetry in a separate cohort. The parent checkpoint's offline comparison is not a measurement of the filtered variant. Verify behaviour and stability before approving it. On upgrades, back up the previous learned folder and replace the managed policy CSV set, rather than overlaying old profiles that were intentionally removed.
- Review source release files from a clean checkout, including stock waypoints and docs; filenames cannot guarantee their contents are non-sensitive. The packager accepts only a verified reviewed bundle with an explicit exact ID approval. It cannot independently prove live trial success, training consent or privacy.

Example maintainer review (private):

```sh
python tools/release/review_policy.py models/v5 models/v5-policy.zip models/v5-reviewed-policy.zip
```

Check the resulting category counts and trial the reported policy ID. Only after satisfactory live review:

```sh
python tools/release/package.py dist/bot-warfare-beta.zip --policy models/v5-reviewed-policy.zip --approve-policy-id "REVIEWED_ID_FROM_REVIEW_OUTPUT" --public-policy-id v5-beta1
```

Review the ZIP and publish only that runtime artifact, never the private input bundle or autogenerated data folders. Test fresh install, explicit disable, existing config, policy upgrade and rollback. A package without --policy is a runtime-only validation artifact, not the prelearned release.

If private data was previously tracked, ignoring it does not remove Git history. Inspect tracked files and history before publication; revoke exposed credentials and coordinate history cleanup if required.

The standalone runtime works without HiveOps. The old manager, agent, scheduler, and admin plugins are no longer maintained in this repository. Private telemetry, evaluation and training scripts remain source-only. HiveOps owns future management, dashboards and integration services.
