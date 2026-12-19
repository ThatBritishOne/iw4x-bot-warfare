![Bot Warfare logo](/bw-assets/bw-logo.png)

# IW4x Bot Warfare

An enhanced fork of [IW4 Bot Warfare](https://github.com/ineedbots/iw4_bot_warfare), a GSC mod for [IW4x](https://iw4x.io/) that brings AI-controlled multiplayer opponents to Call of Duty: Modern Warfare 2.

This fork focuses on more believable bots, improved navigation, tactical behaviour, optional learning from player telemetry and bounded server resource usage.

> **Development status:** Experimental features require IW4x runtime validation and performance benchmarking before production use. Learning and telemetry are optional; no Python, Docker or external AI service is required for normal gameplay.

## Contents

- [Features](#features)
- [Installation](#installation)
- [Configuration](#configuration)
- [Experimental gameplay](#experimental-gameplay)
- [Human perception](#human-perception)
- [Performance and stability](#performance-and-stability)
- [Telemetry and learning](#telemetry-and-learning)
- [Waypoints](#waypoints)
- [Release validation](#release-validation)
- [Changelog](#changelog)
- [Credits](#credits)

## Features

### Core gameplay

- AI clients with native engine movement and input, configurable difficulty, persistent loadouts and individual traits.
- Objective play across standard game modes and supported custom modes.
- Killstreaks, equipment, perks, weapon switching, melee, grenade throwbacks and attachment usage.
- Sprinting, ladder climbing, jump shots, drop shots, camping and teammate following.
- Target awareness, smooth aiming and reactions to gunfire, smoke, flash and stun effects.
- In-game configuration menu and [waypoint editor](/bw-assets/wpedit.md), with CSV waypoint loading.
- No stock GSC file edits; compatibility with other mods is not guaranteed.

### Fork improvements

- Optional human-like perception: restricted vision, reaction delays, controlled turning, peripheral awareness and short-term enemy memory.
- Navigation resource cleanup, bounded pathfinding and console-only stability diagnostics.
- Adaptive encounter behaviour and limited team danger awareness.

- Failed-edge memory and navigation recovery.
- Optional cover, flanking, retreat, hearing and tactical personalities.
- Optional player telemetry, offline statistical training and learned route and crouch preferences.
- Bounded tactical searches, rate-limited combat events and automatic archive/model retention.

## Installation

1. Install and update [IW4x](https://iw4x.io/).
2. Obtain a build from the [fork releases](https://github.com/ThatBritishOne/iw4x-bot-warfare/releases) when available. The [upstream releases](https://github.com/ineedbots/iw4_bot_warfare/releases) and [ModDB release](https://www.moddb.com/mods/bot-warfare/downloads/iw4-bot-warfare-latest) are separate from this fork.
3. For a packaged release, copy the contents of `Move files to root of MW2 folder` into the MW2 installation directory. The expected mod path is `mods/mp_bots/z_svr_bots.iwd`.
4. For a dedicated server, set `fs_game` to `mods/mp_bots`. For local play, select `mp_bots` from the Mods menu and launch it.
5. Start a map.

### Quick start: human-like bots

For an experimental test server, add the following to your server configuration before starting a map. These are suggested settings, not a built-in preset. Existing difficulty settings still apply.

```cfg
set bots_human_perception "1"
set bots_human_vision_dot "0.65"
set bots_human_vision_range "3500"
set bots_human_reaction_ms "300"
set bots_human_turn_rate "300"
set bots_human_weapon_vision "1"
set bots_human_partial_visibility "1"
set bots_human_peripheral "1"
set bots_human_memory_ms "3000"
```

See [Human perception](#human-perception) for details and limitations.

### In-game menu

Press Action Slot 2 (default `5`) to open or close the menu. Use movement keys (WASD) to navigate and Jump (Space) to select.

## Configuration

The following tables document the core DVARs. Experimental options are listed separately below.

### General

| DVAR | Description | Default |
| --- | --- | --- |
| `bots_main` | Enable this mod. | 1 |
| `bots_main_firstIsHost` | The first player to connect will be given host. | 0 |
| `bots_main_GUIDs` | A comma separated list of GUIDs of players who will be given host. | Empty |
| `bots_main_waitForHostTime` | How many seconds to wait for the host player to connect before adding bots to the match. | 10 |
| `bots_main_menu` | Enable the in-game menu for hosts. | 1 |
| `bots_main_awareness_quality` | Bot awareness quality.<br>`0` - Highest (`50ms`).<br>`1` - High (`100ms`).<br>`2` - Medium (`200ms`).<br>`3` - Low (`400ms`).<br>`4` - Lowest (`800ms`). Lower quality reduces system load. | 0 |
| `bots_main_debug` | Enable the in-game waypoint editor at start of the game, or enable bot event prints. <br>`0` - disable<br>`1` - for just debug events<br>`2` - for every event | 0 |
| `bots_main_kickBotsAtEnd` | Kick the bots at the end of a match. | 0 |
| `bots_main_chat` | The rate bots will chat at, set to 0 to disable. | 1.0 |

### Bot population

| DVAR | Description | Default |
| --- | --- | --- |
| `bots_manage_add` | Amount of bots to add to the game, once bots are added, resets back to `0`. | 0 |
| `bots_manage_fill` | Amount of players/bots (look at `bots_manage_fill_mode`) to maintain in the match. | 0 |
| `bots_manage_fill_mode` | `bots_manage_fill` players/bots counting method.<br>`0` - counts both players and bots.<br>`1` - only counts bots.<br>`2` - exactly `0` but auto adjusts `bots_manage_fill` to map.<br>`3` - exactly `1` but auto adjusts `bots_manage_fill` to map.<br>`4` - bots are used for balancing teams.<br>`5` - exactly `4` but auto adjusts `bots_manage_fill` to map. | 0 |
| `bots_manage_fill_watchplayers` | Bots will not be added until one player is in the game | 0 |
| `bots_manage_fill_kick` | If the amount of players/bots in the match exceeds `bots_manage_fill`, kick bots until no longer exceeds. | 0 |
| `bots_manage_fill_spec` | If when counting players for `bots_manage_fill` should include spectators. | 1 |

### Teams

| DVAR | Description | Default |
| --- | --- | --- |
| `bots_team` | One of `autoassign`, `allies`, `axis`, `spectator`, or `custom`. What team the bots should be on. | autoassign |
| `bots_team_amount` | When `bots_team` is set to `custom`. The amount of bots to be placed on the axis team. The remainder will be placed on the allies team. | 0 |
| `bots_team_force` | If the server should force bots' teams according to the `bots_team` value. When `bots_team` is `autoassign`, unbalanced teams will be balanced. This dvar is ignored when `bots_team` is `custom`. | 0 |
| `bots_team_mode` | When `bots_team_force` is `1` and `bots_team` is `autoassign`, players/bots counting method. <br>`0` - counts both players and bots.<br>`1` - only counts bots | 0 |

### Difficulty

| DVAR | Description | Default |
| --- | --- | --- |
| `bots_skill` | Bots' difficulty.<br>`0` - Random difficulty for each bot.<br>`1` - Easiest difficulty for all bots.<br>`2` to `6` - Between easy and hard difficulty for all bots.<br>`7` - The hardest difficulty for all bots.<br>`8` - custom (look at the `bots_skill_<team>_<difficulty>` dvars)<br>`9` - Every difficulty parameter is randomized | 0 |
| `bots_skill_axis_hard` | When `bots_skill` is set to `8`, the amount of hard difficulty bots to set on the axis team. | 0 |
| `bots_skill_axis_med` | When `bots_skill` is set to `8`, the amount of medium difficulty bots to set on the axis team. The remaining bots on the team will be set to easy difficulty. | 0 |
| `bots_skill_allies_hard` | When `bots_skill` is set to `8`, the amount of hard difficulty bots to set on the allies team. | 0 |
| `bots_skill_allies_med` | When `bots_skill` is set to `8`, the amount of medium difficulty bots to set on the allies team. The remaining bots on the team will be set to easy difficulty. | 0 |
| `bots_skill_min` | The minimum difficulty level for the bots. | 1 |
| `bots_skill_max` | The maximum difficulty level for the bots. | 7 |

### Loadouts

| DVAR | Description | Default |
| --- | --- | --- |
| `bots_loadout_reasonable` | If the bots should filter bad performing create-a-class selections. | 0 |
| `bots_loadout_allow_op` | If the bots should be able to use overpowered and annoying create-a-class selections. | 1 |
| `bots_loadout_rank` | What rank to set the bots.<br>`-1` - Average of all players in the match.<br>`0` - All random.<br>`1` or higher - Sets the bots' rank to this. | -1 |
| `bots_loadout_prestige` | What prestige to set the bots.<br>`-1` - Same as host player in the match.<br>`-2` - All random.<br>`0` or higher - Sets the bots' prestige to this. | -1 |

### Gameplay

| DVAR | Description | Default |
| --- | --- | --- |
| `bots_play_move` | If the bots can move. | 1 |
| `bots_play_knife` | If the bots can knife. | 1 |
| `bots_play_fire` | If the bots can fire. | 1 |
| `bots_play_nade` | If the bots can grenade. | 1 |
| `bots_play_take_carepackages` | If the bots can take carepackages. | 1 |
| `bots_play_obj` | If the bots can play the objective. | 1 |
| `bots_play_camp` | If the bots can camp. | 1 |
| `bots_play_jumpdrop` | If the bots can jump/drop shot. | 1 |
| `bots_play_target_other` | If the bots can target other entities other than players. | 1 |
| `bots_play_killstreak` | If the bots can call in killstreaks. | 1 |
| `bots_play_ads` | If the bots can aim down sights. | 1 |
| `bots_play_aim` | If the bots can aim. | 1 |

## Experimental gameplay

### Navigation

| DVAR | Default | Purpose |
| --- | --- | --- |
| `bots_nav_check_ms` | 2000 | Progress check interval (2000–5000 ms). |
| `bots_nav_penalty_ms` | 15000 | Failed edge memory duration (1000–60000 ms). |
| `bots_nav_penalty_cost` | 12 | Additional route cost factor (1–50). |
| `bots_nav_diag` | 0 | Enable BWNAV failed-edge console logs. |

Out-of-range tuning values fall back to defaults. Each bot remembers up to eight directed edges per life.

### Combat behaviour

All options default to disabled pending runtime testing.

| DVAR | Default | Description |
| --- | --- | --- |
| `bots_combat_reload` | 0 | Allow low-ammo reloads after losing sight of a target for at least 1.5 seconds. |
| `bots_combat_cover` | 0 | Injured bots may seek nearby occluded adjacent waypoints. |
| `bots_combat_flank` | 0 | Sample up to eight adjacent occluded lateral approaches after losing a target for 1–3 seconds; six-second attempt cooldown. |
| `bots_combat_nade` | 0 | Restrict pursuit grenade attempts to observations at most three seconds old, with an eight-second cooldown. |

Cover search samples at most eight adjacent waypoints per attempt, with a five-second cooldown. It does not guarantee safe cover or account for other enemies. The health threshold assumes standard 100-health gameplay.

Flanking uses existing target memory, avoids the last selected approach per life, and favours closer approaches for shotguns. It does not guarantee a successful flank. Both options require runtime testing.

#### Retreat and combat diagnostics

| DVAR | Default | Description |
| --- | --- | --- |
| `bots_combat_retreat` | 0 | Seek nearby occluded cover at health <= 25, or with a sniper at health <= 60 and observed threat within 160 units. Six-second attempt cooldown. |
| `bots_combat_diag` | 0 | Log selected cover, flank and retreat actions as BWCOMBAT events. |

Retreat requires a previously observed target and at most 1.5 seconds without trace. It respects scripted objectives and does not guarantee escape. Logs record selections, not outcomes. Flanking also requires a previous observation. All features require runtime testing.

#### Tactical awareness

All options default to 0 (disabled). Enable separately for testing.

| DVAR | Default | Description |
| --- | --- | --- |
| `bots_combat_hearing` | 0 | Investigate approximate recent gunfire locations within 768 units; five-second scan cooldown. Does not assign an aim target. |
| `bots_combat_multi_cover` | 0 | Check cover against up to three additional recently observed enemies. Requires cover, retreat or spacing to be enabled. |
| `bots_combat_danger_memory` | 0 | Avoid flank candidates near the last position where the bot received at least 25 damage, for ten seconds. Requires flanking. |
| `bots_combat_spacing` | 0 | Snipers may seek cover when an observed enemy is within 256 units; six-second cooldown. |

Hearing is a distance-based approximation, not an engine acoustic simulation; suppressors and occlusion are not modelled. Danger memory is a damage proxy, not an engagement outcome tracker. Diagnostics log selections, not success. Runtime validation required.

### Personalities

`bots_personality` (default 0) enables seven randomly assigned playstyles. `bots_personality_diag` (default 0) logs assignments on connection when enabled. Profiles persist through the existing bot persistence dictionary; they do not change aim, reaction times or base skill. Modifiers apply at decision time, so disabling the option restores the original probabilities without resetting bots. Zero and 100 percent base settings are preserved.

Profiles: balanced (unchanged), aggressive (more sprinting, less camping), defensive (more crouching and camping), tactical (more strafing and grenade attempts), objective (less camping), support (more teammate following), opportunist (more sprinting and grenade attempts). These are probability biases, not new objective or flank planners. Runtime validation required.

#### Tactical personalities

`bots_personality_tactics` (default 0) additionally requires `bots_personality 1`. It scales existing cover/flank attempt cooldowns, critical retreat health and ordinary waypoint camping duration by profile. Combat features still require their respective DVARs. Balanced bots retain the original values. No aim, skill or scripted objective settings are changed. Cooldowns affect attempt eligibility, not guaranteed tactical success. Runtime validation required.

#### Natural tactical variation

`bots_personality_natural` (default 0) requires `bots_personality 1`. It varies cover and flank cooldowns by a fixed per-life factor of 85–115%, biases flank scoring towards weapon/profile preferred distances, and avoids the last four selected tactical destinations for eight seconds. Existing combat feature switches still apply. Memory tracks selections, not outcomes; it can temporarily exclude useful cover. Runtime validation required.

### Adaptive tactical memory

`bots_adaptive_tactics` (default 0) enables temporary personal memory of enemy-player deaths. Each bot retains at most four death locations across respawns; entries expire for decision purposes after 30 seconds. Flank candidates within 128 units of a recent death receive a 0.25 score penalty, not a hard exclusion. After two or more enemy-player deaths separated by at most 30 seconds, the existing retreat health threshold increases by up to 10 (capped at 45 unless already higher) for 30 seconds after the last death. Existing retreat and flank switches, objective safeguards and search budgets still apply. No additional threads, traces, waypoint searches or disk writes are introduced. Memory is local to the bot entity and is not persisted to disk. Death locations are risk proxies, not confirmed failed tactics. Runtime validation required.

### Adaptive encounter behaviour and team awareness

| DVAR | Default | Description |
| --- | --- | --- |
| `bots_adaptive_behavior` | 0 | Temporary movement probability biases following enemy kills or repeated deaths. |
| `bots_team_tactics` | 0 | Penalise flank candidates near the latest friendly bot death in team modes. Requires flanking. |

Encounter biases expire after 15 seconds for kills and 30 seconds for deaths. Team memory holds one location per team for 15 seconds; it does not share enemy positions or aim targets. Neither feature adds threads, traces or waypoint searches. These are heuristics, not reinforcement learning. Runtime testing is required.

### Human perception

Opt in with `set bots_human_perception "1"` before map start. Defaults preserve legacy behaviour when disabled. Ordinary infantry player targeting uses a hard range cap and a forward cone even for previously tracked enemies; damage callbacks no longer grant automatic visibility. Existing smoke, bone visibility and skill checks remain active. Remote-controlled weapons retain their original targeting. Script-directed targets are not subject to the ordinary player scan range/cone checks.

| DVAR | Default | Meaning |
| --- | --- | --- |
| `bots_human_perception` | 0 | Enable experimental perception and aim restrictions |
| `bots_human_vision_dot` | 0.65 | Minimum forward dot product (about 99 degrees total cone); existing narrower skill/ADS cone remains |
| `bots_human_vision_range` | 3500 | Maximum ordinary player detection distance in game units (512–15000) |
| `bots_human_reaction_ms` | 300 | Minimum weighted visible time and target-switch delay, plus 0–150 ms per target; slower skill settings remain |
| `bots_human_turn_rate` | 300 | Maximum degrees per second per pitch/yaw axis (90–720), including navigation aim |

The option also removes the close-range firearm alignment bypass and automatic after-target firing for infantry. The advanced options below extend this behaviour. Test on a separate server: rear attacks, corners, smoke, long sightlines, reacquisition, close combat, navigation and killstreaks. GSC compilation and live balance validation are required before release.

#### Advanced perception

With human perception enabled, these additional settings apply:

| DVAR | Default | Effect |
| --- | --- | --- |
| `bots_human_weapon_vision` | 1 | Pistols/shotguns use 65% and SMGs 80% of the configured detection cap |
| `bots_human_partial_visibility` | 1 | Require a visible head or upper torso; ankle-only visibility is insufficient |
| `bots_human_peripheral` | 1 | Nearby moving enemies outside direct vision may prompt an approximate look direction, not a firing target |
| `bots_human_memory_ms` | 3000 | Cap lost-target memory (500–5000 ms), preserving shorter skill limits |

Damage direction can prompt an approximate look direction without granting visibility. Reacquisition requires fresh visibility time. Human infantry aiming disables velocity prediction and blind after-target firing/grenade selection. Existing approximate sound investigation remains unchanged. Remote and script targeting retain their special handling. Damage direction sign, trace behaviour and gameplay balance require engine validation.

#### Validation checklist

- Compare enabled/disabled on identical maps and bot skill; test rear damage, peripheral movement, ankle-only exposure, short peeks, repeated LOS loss and weapon range boundaries.
- Verify damage direction points toward incoming fire, not away; verify navigation, objective scripts and remote weapons still work.
- Check compile/runtime logs, map rotation, CPU, memory and BWPERF before wider deployment.
- Disable `bots_human_perception` to return to legacy targeting if regressions occur.

### Situational intelligence

Optional named bot personalities, shelter seeking, streak-aware risk and
target prioritisation, skill-based perception and additional fairness
restrictions are available for isolated testing. All new options default to
off; existing learned policies and telemetry formats remain compatible.
See [Phase 12 configuration, limitations and test plan](tools/telemetry/PHASE12.md)
and [example configuration](botwarfare-phase12.example.cfg). The independent
human context stream supports future training, not automatic online learning.

## Performance and stability

### Stability diagnostics and navigation safeguards

`bots_main_diag` defaults to `0`. Set it to `1` for console-only `BWDIAG` map initialization, five-second heartbeat, stall warnings and periodic population census. This implementation does not write separate diagnostic files; `bots_main_diag_file` is not used. All new combat, navigation, personality, performance and telemetry records use the registered console builtin rather than developer-script printing.

A* searches and parent reconstruction are bounded regardless of diagnostic settings. Waypoint usage is released on path replacement and cleanup, using the team that originally reserved the path. Tactical grenade selection uses a filtered pool instead of an unbounded rejection loop.

These changes require in-game validation, including death, disconnect, team change, repeated path replacement and map rotation. Existing server settings and waypoint files are not changed.

### Tactical search budgets and combat events

- `bots_telemetry_events` (default 0): requires `bots_telemetry 1`. Logs human-versus-human damage/death callback observations after both players have a sample ID.
- `bots_telemetry_event_limit` (default 32, clamped 1–64): shared event allowance per one-second window. Excess events are dropped, never queued.
- `bots_perf_tactical_budget` (default 12): shared cover/flank search allowance per one-second window; 0 disables the limit. Denied searches return no goal and existing fallback logic applies.
- `bots_perf_diag` (default 0): emits `BWPERF` allowed/dropped counters every 60 seconds. These are counts, not CPU timings.

`BWEVENT|1|map|gametype|time_ms|damage_or_death|attacker_id|victim_id|callback_damage|distance` records are separate from sample telemetry. Damage is the callback argument, not verified applied damage; death records may overlap damage records. Distance is between player origins, not projectile travel distance. Events are lossy and not yet consumed by the training pipeline. Existing archive cleanup does not manage source console logs; configure log rotation on your host. No persistent identifiers are added. Enable only with appropriate player notice.

Benchmark before production deployment. Fixed-window limits do not guarantee frame-time bounds or fairness between bots. No adaptive load detection is included.

### Performance presets and pathfinding diagnostics

`bots_perf_preset` defaults to `0` (custom/legacy). `1` (performance) caps positive tactical budgets at six searches per second and samples up to four candidates per search. `2` (balanced) retains the configured budget and eight candidates. `3` (advanced) raises the standard budget of 12 to 24; other configured budgets are retained. A budget of zero still disables rate limiting. Presets do not alter skill or awareness quality.

With `bots_perf_diag 1`, `BWPERF|astar` reports calls, empty paths, total heap pops (`nodes`) and maximum heap pops per search every 60 seconds. These are workload proxies, not CPU or frame timings. Counters are reset after each reporting interval; no per-search history is retained. Tactical search calculations and A* goal coordinates are reused within each synchronous search. No cross-search path cache is introduced because congestion and failed-edge penalties can change.

Benchmark on a test server before enabling advanced settings. Compare identical maps, bot counts and game modes with diagnostics enabled for both runs. The performance preset can reduce tactical coverage; no measured CPU improvement or adaptive load detection is claimed.

## Telemetry and learning

Telemetry is optional. The offline tools support Python 3.9+ on Windows and Linux without third-party packages.

### Player telemetry (schema 1 compatibility)

Disabled by default. Set `bots_telemetry 1` to collect human gameplay samples in the server console; `bots_telemetry_ms` defaults to 1000 and is clamped to 500–5000 ms. Notify players before enabling and restrict access to logs. Use a short retention period. Samples are pseudonymous, not guaranteed anonymous: a map-local connection number links observations. No names, GUIDs, IP addresses or chat are emitted by this collector. Other server logs may contain those details.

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

## Waypoints

Waypoints are stored in CSV format and loaded at runtime.

[Here is a tool](https://github.com/ineedbots/bw_node_tools/blob/master/src/gscwptocsv.js) that will convert a PeZBOT GSC into the CSV format.

### Waypoint creators

VicRattlehead

Boxhead78

IKennyAgain

## Release validation

See [performance and stability testing](tools/performance/TESTING.md). The portable `tools/performance/report.py` summarises diagnostic counters from captured logs. Live compilation, benchmarks and soak tests remain release gates.

## Changelog

### Fork development highlights

- Human perception and reaction limits, with optional weapon-specific vision and target memory.
- Tactical combat, personalities and adaptive behaviour.
- Navigation recovery, bounded searches and stability diagnostics.
- Optional telemetry and offline statistical learning.

These are development changes, not a validated public release.

### Upstream release history

- v2.3.0
	- Fixed bots aiming in ac130/chopper being broken at times
	- Bots properly use pred missiles
	- Smoothed bot aim at range
	- Fixed bots_manage_fill_spec players being counted with bots_manage_fill_mode 1 (bot only)
	- Added bots_manage_fill_watchplayers dvar
	- Bots hop off turrets if they get stuck on one
	- Fixed script variable leak with opening and closing the in-game menu

- v2.2.0
	- Bots can now melee lunge
	- Fixed some chat related script runtime errors
	- Works with latest IW4x
	- Waypoints only load from csv now
	- Fix bots possibly being stuck in sab
	- Major cleanup

- v2.1.0
	- Bot chatter system, bots_main_chat
	- Greatly reduce script variable usage
	- Fix bots slowly reacting in remote streaks
	- Improved bots mantling and stuck
	- Improved bots aim
	- Fix some runtime errors
	- Fixed bots aim in third person
	- Bots sprint more
	- Improved bots sight on enemies
	- Bots play hidden gamemodes like one-flag and arena
	- Bots do random actions while waiting at an objective
	- Improved bots from getting stuck
	- Better bot difficulty management, bots_skill_min and bots_skill_max

- v2.0.1
	- Reduced bots crouching
	- Increased bots sprinting
	- Improved bots mantling, crouching and knifing glass when needed
	- Fixed possible script runtime errors
	- Fixed demolition spawn killing
	- Improved domination
	- Bots use explosives more if they have it
	- Fixed bots moving their player when using remote
	- Bots aim slower when ads'ing
	- Fixed bots holding breath
	- Bots are more smart when waiting for carepackages
	- Improved and fixed various waypoints for maps
	- Fixed bots rubberbanding movement when their goal changes
	- Added bots quickscoping with snipers
	- Added bots reload canceling and fast swaps
	- Bots use C4
	- Improved revenge
	- Bots can swap weapons on spawn more likely

- v2.0.0
	- Initial reboot release

- TODOs
	- Recoil for bots (engine, maybe script)
	- Use static turrets in maps

## Credits

Fork maintained by [ThatBritishOne](https://github.com/ThatBritishOne). Original project and contributor credits:

- IW4x Team - https://github.com/iw4x/iw4x-client
- CoD4x Team - https://github.com/callofduty4x/CoD4x_Server
- INeedGames - http://www.moddb.com/mods/bot-warfare
- tinkie101 - https://web.archive.org/web/20120326060712/http://alteriw.net/viewtopic.php?f=72&t=4869
- PeZBot team - http://www.moddb.com/mods/pezbot
- apdonato - https://web.archive.org/web/20240516065610/http://rsebots.blogspot.com/
- Ability
- Salvation
- VicRattlehead - https://www.moddb.com/members/vicrattlehead

Feel free to use code, host on other sites, host on servers, mod it and merge mods with it, just give credit where credit is due!
	-INeedGames/INeedBot(s) @ ineedbots@outlook.com
