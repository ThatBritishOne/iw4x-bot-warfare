![GitHub Logo](/bw-assets/bw-logo.png)

# IW4 Bot Warfare
Bot Warfare is a GSC mod for [IW4x](https://iw4x.io/).

It aims to add playable AI to the multiplayer games of Modern Warfare 2.

You can find the ModDB release post [here](https://www.moddb.com/mods/bot-warfare/downloads/iw4-bot-warfare-latest).

## Contents
- [Features](#Features)
- [Installation](#Installation)
- [Documentation](#Documentation)
- [Changelog](#Changelog)
- [Credits](#Credits)

## Features
- A Waypoint Editor for creating and modifying bot's waypoints of traversing the map. Have a look at [Using the Waypoint editor](/bw-assets/wpedit.md).

- A clean and nice menu, you can edit every bot DVAR within in-game.

- Everything can be customized, ideal for both personal use and dedicated servers. Have a look at [Documentation](#Documentation) to see whats possible!

- This mod does not edit ANY stock .gsc files, meaning EVERY other mod is compatible with this mod. Mod doesn't add anything unnecessary, what you see is what you get.

- Loading waypoints from CSV files.

- Adds AI clients to multiplayer games to simulate playing real players. (essentially Combat Training for MW2)
	- Bots move around the maps with native engine input. (all normal maps, most to all custom maps)
	- Bots press all the buttons with native engine input (ads, sprint, jump, etc)
	- Bots play all gamemodes/objectives, they capture flags, plant, defuse bombs, etc. ( all normal modes, most custom modes)
	- Bots use all killstreaks. Including AC130 and chopper gunner.
	- Bots target killstreaks, use stingers and other weapons to take out all killstreaks. ( even sentry guns)
	- Bots can capture and steal care packages.
	- Bots target equipment, and can even camp TIs.
	- Bots can camp randomly or when about to use the laptop.
	- Bots can follow others on own will.
	- Bots have smooth and realistic aim.
	- Bots respond smartly to their surroundings, they will go to you if you shoot, uav, etc.
	- Bots use all deathstreaks, perks and weapons. (including javelin)
	- Bots difficulty level can be customized and are accurate. (hard is hard, easy is easy, etc.)
	- Bots each all have different classes, traits, and difficulty and remember it all.
	- Bots switch from between primaries and secondaries.
	- Bots can grenade, place claymores and TIs, they even use grenades and tubes in preset map locations.
	- Bots use grenade launchers and shotgun attachments.
	- Bots can melee people and sentry guns.
	- Bots can run!
	- Bots can climb ladders!
	- Bots jump shot and drop shot.
	- Bots detect smoke grenades, stun grenades, flashed and airstrike slows.
	- Bots will remember their class, killstreak, skill and traits, even on multiround based gametypes.
	- Bots can throwback grenades.
	- ... And pretty much everything you expect a Combat Training bot to have

## Installation
0. Make sure that [IW4x](https://iw4x.io/) is installed, updated and working properly.
	- Download the [latest release](https://github.com/ineedbots/iw4_bot_warfare/releases) of Bot Warfare.
1. Locate your MW2 install folder.
2. Move the files/folders found in `Move files to root of MW2 folder` from the Bot Warfare release archive you downloaded into the root of your MW2 install folder.
	- The folder/file structure should follow as `.MW2 game folder\mods\mp_bots\z_svr_bots.iwd`.
3. The mod is now installed, now run your game.
	- If you are a dedicated server, you will need to set the DVAR `fs_game` to `mods/mp_bots`
	- If you are not a dedicated server, open the `Mods` option from the main menu of the game and select `mp_bots` and then `Launch`.
4. The mod should be loaded! Now go start a map and play!

## Documentation

### Menu Usage
- You can open the menu by pressing the Action Slot 2 key (default '5').

- You can navigate the options by pressing your movement keys (default WASD), and you can select options by pressing your jump key (default SPACE).

- Pressing the menu button again closes menus.

### DVARs
| Dvar                             | Description                                                                                 | Default Value |
|----------------------------------|---------------------------------------------------------------------------------------------|--------------:|
| bots_main                        | Enable this mod.                                                                            | 1             |
| bots_main_firstIsHost            | The first player to connect will be given host.                                             | 0             |
| bots_main_GUIDs                  | A comma separated list of GUIDs of players who will be given host.                          |               |
| bots_main_waitForHostTime        | How many seconds to wait for the host player to connect before adding bots to the match.    | 10            |
| bots_main_menu                   | Enable the in-game menu for hosts.                                                          | 1             |
| bots_main_awareness_quality      | Bot awareness quality.<ul><li>`0` - Highest (`50ms`).</li><li>`1` - High (`100ms`).</li><li>`2` - Medium (`200ms`).</li><li>`3` - Low (`400ms`).</li><li>`4` - Lowest (`800ms`).</li></ul> Lower quality reduces system load. | 0 |
| bots_main_debug                  | Enable the in-game waypoint editor at start of the game, or enable bot event prints. <ul><li>`0` - disable</li><li>`1` - for just debug events</li><li>`2` - for every event</li><ul> | 0 |
| bots_main_kickBotsAtEnd          | Kick the bots at the end of a match.                                                        | 0             |
| bots_main_chat                   | The rate bots will chat at, set to 0 to disable.                                            | 1.0           |
| bots_manage_add                  | Amount of bots to add to the game, once bots are added, resets back to `0`.                 | 0             |
| bots_manage_fill                 | Amount of players/bots (look at `bots_manage_fill_mode`) to maintain in the match.          | 0             |
| bots_manage_fill_mode            | `bots_manage_fill` players/bots counting method.<ul><li>`0` - counts both players and bots.</li><li>`1` - only counts bots.</li><li>`2` - exactly `0` but auto adjusts `bots_manage_fill` to map.</li><li>`3` - exactly `1` but auto adjusts `bots_manage_fill` to map.</li><li>`4` - bots are used for balancing teams.</li><li>`5` - exactly `4` but auto adjusts `bots_manage_fill` to map.</li></ul> | 0 |
| bots_manage_fill_watchplayers    | Bots will not be added until one player is in the game                                      | 0             |
| bots_manage_fill_kick            | If the amount of players/bots in the match exceeds `bots_manage_fill`, kick bots until no longer exceeds. | 0 |
| bots_manage_fill_spec            | If when counting players for `bots_manage_fill` should include spectators.                  | 1             |
| bots_team                        | One of `autoassign`, `allies`, `axis`, `spectator`, or `custom`. What team the bots should be on. | autoassign |
| bots_team_amount                 | When `bots_team` is set to `custom`. The amount of bots to be placed on the axis team. The remainder will be placed on the allies team. | 0 |
| bots_team_force                  | If the server should force bots' teams according to the `bots_team` value. When `bots_team` is `autoassign`, unbalanced teams will be balanced. This dvar is ignored when `bots_team` is `custom`. | 0 |
| bots_team_mode                   | When `bots_team_force` is `1` and `bots_team` is `autoassign`, players/bots counting method. <ul><li>`0` - counts both players and bots.</li><li>`1` - only counts bots</li></ul> | 0 |
| bots_skill                       | Bots' difficulty.<ul><li>`0` - Random difficulty for each bot.</li><li>`1` - Easiest difficulty for all bots.</li><li>`2` to `6` - Between easy and hard difficulty for all bots.</li><li>`7` - The hardest difficulty for all bots.</li><li>`8` - custom (look at the `bots_skill_<team>_<difficulty>` dvars)</li><li>`9` - Every difficulty parameter is randomized</li></ul> | 0 |
| bots_skill_axis_hard             | When `bots_skill` is set to `8`, the amount of hard difficulty bots to set on the axis team. | 0            |
| bots_skill_axis_med              | When `bots_skill` is set to `8`, the amount of medium difficulty bots to set on the axis team. The remaining bots on the team will be set to easy difficulty. | 0 |
| bots_skill_allies_hard           | When `bots_skill` is set to `8`, the amount of hard difficulty bots to set on the allies team. | 0          |
| bots_skill_allies_med            | When `bots_skill` is set to `8`, the amount of medium difficulty bots to set on the allies team. The remaining bots on the team will be set to easy difficulty. | 0 |
| bots_skill_min                   | The minimum difficulty level for the bots.                                                     | 1          |
| bots_skill_max                   | The maximum difficulty level for the bots.                                                     | 7          |
| bots_loadout_reasonable          | If the bots should filter bad performing create-a-class selections.                            | 0          |
| bots_loadout_allow_op            | If the bots should be able to use overpowered and annoying create-a-class selections.          | 1          |
| bots_loadout_rank                | What rank to set the bots.<ul><li>`-1` - Average of all players in the match.</li><li>`0` - All random.</li><li>`1` or higher - Sets the bots' rank to this.</li></ul> | -1 |
| bots_loadout_prestige            | What prestige to set the bots.<ul><li>`-1` - Same as host player in the match.</li><li>`-2` - All random.</li><li>`0` or higher - Sets the bots' prestige to this.</li></ul> | -1 |
| bots_play_move                   | If the bots can move.                                                                          | 1          |
| bots_play_knife                  | If the bots can knife.                                                                         | 1          |
| bots_play_fire                   | If the bots can fire.                                                                          | 1          |
| bots_play_nade                   | If the bots can grenade.                                                                       | 1          |
| bots_play_take_carepackages      | If the bots can take carepackages.                                                             | 1          |
| bots_play_obj                    | If the bots can play the objective.                                                            | 1          |
| bots_play_camp                   | If the bots can camp.                                                                          | 1          |
| bots_play_jumpdrop               | If the bots can jump/drop shot.                                                                | 1          |
| bots_play_target_other           | If the bots can target other entities other than players.                                      | 1          |
| bots_play_killstreak             | If the bots can call in killstreaks.                                                           | 1          |
| bots_play_ads                    | If the bots can aim down sights.                                                               | 1          |
| bots_play_aim                    | If the bots can aim.                                                                           | 1          |

## Changelog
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

## Navigation tuning (experimental)

| DVAR | Default | Purpose |
| --- | --- | --- |
| `bots_nav_check_ms` | 2000 | Progress check interval (2000–5000 ms). |
| `bots_nav_penalty_ms` | 15000 | Failed edge memory duration (1000–60000 ms). |
| `bots_nav_penalty_cost` | 12 | Additional route cost factor (1–50). |
| `bots_nav_diag` | 0 | Enable BWNAV failed-edge console logs. |

Out-of-range tuning values fall back to defaults. Each bot remembers up to eight directed edges per life.

### Experimental combat behaviour

All options default to disabled pending runtime testing.

| DVAR | Default | Description |
| --- | --- | --- |
| `bots_combat_reload` | 0 | Allow low-ammo reloads after losing sight of a target for at least 1.5 seconds. |
| `bots_combat_cover` | 0 | Injured bots may seek nearby occluded adjacent waypoints. |
| `bots_combat_flank` | 0 | Sample up to eight adjacent occluded lateral approaches after losing a target for 1–3 seconds; six-second attempt cooldown. |
| `bots_combat_nade` | 0 | Restrict pursuit grenade attempts to observations at most three seconds old, with an eight-second cooldown. |

Cover search samples at most eight adjacent waypoints per attempt, with a five-second cooldown. It does not guarantee safe cover or account for other enemies. The health threshold assumes standard 100-health gameplay.

Flanking uses existing target memory, avoids the last selected approach per life, and favours closer approaches for shotguns. It does not guarantee a successful flank. Both options require runtime testing.

### Retreat and combat diagnostics

| DVAR | Default | Description |
| --- | --- | --- |
| `bots_combat_retreat` | 0 | Seek nearby occluded cover at health <= 25, or with a sniper at health <= 60 and observed threat within 160 units. Six-second attempt cooldown. |
| `bots_combat_diag` | 0 | Log selected cover, flank and retreat actions as BWCOMBAT events. |

Retreat requires a previously observed target and at most 1.5 seconds without trace. It respects scripted objectives and does not guarantee escape. Logs record selections, not outcomes. Flanking also requires a previous observation. All features require runtime testing.

### Experimental tactical awareness

All options default to 0 (disabled). Enable separately for testing.

| DVAR | Default | Description |
| --- | --- | --- |
| `bots_combat_hearing` | 0 | Investigate approximate recent gunfire locations within 768 units; five-second scan cooldown. Does not assign an aim target. |
| `bots_combat_multi_cover` | 0 | Check cover against up to three additional recently observed enemies. Requires cover, retreat or spacing to be enabled. |
| `bots_combat_danger_memory` | 0 | Avoid flank candidates near the last position where the bot received at least 25 damage, for ten seconds. Requires flanking. |
| `bots_combat_spacing` | 0 | Snipers may seek cover when an observed enemy is within 256 units; six-second cooldown. |

Hearing is a distance-based approximation, not an engine acoustic simulation; suppressors and occlusion are not modelled. Danger memory is a damage proxy, not an engagement outcome tracker. Diagnostics log selections, not success. Runtime validation required.


### Experimental personalities

`bots_personality` (default 0) enables seven randomly assigned playstyles. `bots_personality_diag` (default 0) logs assignments on connection when enabled. Profiles persist through the existing bot persistence dictionary; they do not change aim, reaction times or base skill. Modifiers apply at decision time, so disabling the option restores the original probabilities without resetting bots. Zero and 100 percent base settings are preserved.

Profiles: balanced (unchanged), aggressive (more sprinting, less camping), defensive (more crouching and camping), tactical (more strafing and grenade attempts), objective (less camping), support (more teammate following), opportunist (more sprinting and grenade attempts). These are probability biases, not new objective or flank planners. Runtime validation required.

### Experimental tactical personalities

`bots_personality_tactics` (default 0) additionally requires `bots_personality 1`. It scales existing cover/flank attempt cooldowns, critical retreat health and ordinary waypoint camping duration by profile. Combat features still require their respective DVARs. Balanced bots retain the original values. No aim, skill or scripted objective settings are changed. Cooldowns affect attempt eligibility, not guaranteed tactical success. Runtime validation required.

### Experimental natural tactical variation

`bots_personality_natural` (default 0) requires `bots_personality 1`. It varies cover and flank cooldowns by a fixed per-life factor of 85–115%, biases flank scoring towards weapon/profile preferred distances, and avoids the last four selected tactical destinations for eight seconds. Existing combat feature switches still apply. Memory tracks selections, not outcomes; it can temporarily exclude useful cover. Runtime validation required.


### Experimental player telemetry (schema 1)

Disabled by default. Set `bots_telemetry 1` to collect human gameplay samples in the server console; `bots_telemetry_ms` defaults to 1000 and is clamped to 500–5000 ms. Notify players before enabling and restrict access to logs. Use a short retention period. Samples are pseudonymous, not guaranteed anonymous: a map-local connection number links observations. No names, GUIDs, IP addresses or chat are emitted by this collector. Other server logs may contain those details.

Records: `BWTELEMETRY|1|start|map|gametype` and `BWTELEMETRY|1|sample|time_ms|connection_id|x|y|z|vx|vy|vz|stance|weapon_class|recent_fire`. Positions and velocities are integer game units. Recent fire is the existing one-second firing flag, not an exact shot count. No waypoint lookup, traces or inference are performed. Map changes or re-enabling produce a start marker. IDs are map-local and must not be joined across sessions. Export one server log at a time with `python tools/telemetry/export.py input.log output.csv`. No training or live behaviour changes are introduced. Runtime validation required.

### Extended telemetry and retention (schema 2)

Schema 2 adds a spawn counter, ADS percentage, grounded flag and health to samples. The exporter accepts both schemas. A grounded flag is not a jump event; health samples are not damage events. Spawn counters may start at zero if a spawn notification was missed.

Use a dedicated archive directory for completed CSV gzip files only. Export to a temporary CSV, check accepted/rejected counts, then compress and move the completed archive into that directory. Preview cleanup with `python3 tools/telemetry/cleanup.py /var/lib/bw-telemetry/archives`; add `--apply` to delete expired or oldest over-budget archives. Schedule hourly with cron. Default retention is 30 days and 1024 MiB of completed archives. Active logs and raw files are never deleted by this tool. Configure Docker log rotation separately (json-file max-size 20m, max-file 5; container recreation required). Rotation can discard unexported data; export frequently. No automatic in-game disk monitoring or collection pause is implemented.

### Portable telemetry pipeline

Python 3.9+; no Docker or third-party packages required. Enable telemetry and configure your server to retain console output in a readable log containing `BWTELEMETRY` records. Verify that the chosen game log actually contains those records; some installations require console redirection instead.

Run periodically (Windows Task Scheduler or Linux cron):

```sh
python tools/telemetry/pipeline.py /path/to/console.log /path/to/telemetry/server1
```

Use a separate output directory per server and log source. Each invocation reads up to 4 MiB of complete lines, remembers its byte offset and map context, and writes compressed CSV archives. Repeated invocations on an unchanged log do not re-export samples. Defaults: 30 days, 1024 MiB compressed archives, 512 MiB minimum free space. Override with `--days`, `--max-mib`, `--min-free-mib`, `--batch-mib`. Schedule frequently enough to keep up with input. On Docker, redirect console output into a managed file or use the existing exporter on separately captured logs. Do not repeatedly append overlapping `docker logs --since` output.

The collector never deletes source logs. Configure rotation separately, and retain rotated files until collected. Rotation between invocations can lose unread records; replaying overlapping files can duplicate records. The free-space guard pauses exporting, not in-game logging. Archive retention is enforced after each successful batch and before reading. A stale `.collector.lock` directory may be removed manually only after verifying no collector is running. Keep the output directory private and outside the game installation. Inform players about telemetry and retention.
# IW4 Bot Warfare Waypoints

Welcome to the collection of waypoints for IW4 Bot Warfare.

This repo contains all of the waypoints in CSV format, a format that Bot Warfare can read at run time.


[Here is a tool](https://github.com/ineedbots/bw_node_tools/blob/master/src/gscwptocsv.js) that will convert a PeZBOT GSC into the CSV format.



## Waypoint Creators

VicRattlehead

Boxhead78

IKennyAgain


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

Requires Python 3.9+ and no external dependencies. Windows and Linux use the same arguments. Models contain aggregate stance, weapon usage, movement speed, firing rates and smoothed directed waypoint transition probabilities per map and game mode. Route distributions require 20 observed departures per node; profiles require 500 samples by default. Graph SHA-256 identifies the waypoint file used for training. These are offline statistics, not yet consumed by GSC. Weapon usage is marginal, not weapon-conditioned behaviour.

Options: `--min-samples`, `--min-transitions`, `--keep` (default 5), `--max-mib` (default 64). Use a dedicated model directory. Successful publication atomically writes a versioned JSON model and prunes older matching model files. Insufficient data leaves existing models unchanged. A stale `.train.lock` after an interrupted process must be removed manually after verifying no trainer is running. Source reports and logs are never deleted by this tool. Do not train concurrently with waypoint editing.

### Optional learned routes

Export a trained model against the exact waypoint CSVs used for training:

`python tools/telemetry/deploy.py models/model-EXAMPLE.json scriptdata/waypoints scriptdata/learned`

Copy the generated `scriptdata/learned` files to the server's scriptdata directory. Set `bots_learned_routes 1` and `bots_learned_influence 20` before map load. Influence is a percentage (0–50); less popular edges receive up to that much additional base cost. Greedy paths are unchanged. Missing or rejected profiles use standard navigation. Disable with `bots_learned_routes 0`; enabling requires a map reload. Export checks the full CSV SHA-256; runtime checks node count, exported edge connectivity and endpoint coordinates, not the full hash. Export at most 512 penalties per profile. Files are overwritten per map/mode; remove obsolete profiles manually. Only install trusted generated files. No Python is needed on the game server.

### Optional learned combat stance

Re-run analyze.py, train.py and deploy.py on existing telemetry. The model records stance, speed and ADS by weapon class during recent firing (a combat proxy). At least 100 firing samples per class are required. Only crouch preference affects gameplay; ADS, speed and prone statistics are informational. Enable `bots_learned_combat 1` before a map reload and set `bots_learned_combat_influence 20` (0–50). Missing profiles preserve existing behaviour. Profiles are overwritten per map/mode; remove obsolete map/mode files manually. No Python or Docker is required on the game server.

### Observed combat outcomes

The existing analysis and training commands now include weapon-class and stance/movement groups for consecutive firing observations. Only same-life intervals within the configured observation gap are used. Groups with at least 100 intervals are included in models. Health loss is a net sampled health change, not confirmed damage; deaths, healing between samples, opponent distance and damage dealt cannot be inferred reliably. Movement is displacement, not retreat intent. These statistics are diagnostic only and do not alter live bots. Existing retention limits apply; no additional raw logs are created.


### Bounded combat events and tactical search diagnostics

- `bots_telemetry_events` (default 0): requires `bots_telemetry 1`. Logs human-versus-human damage/death callback observations after both players have a sample ID.
- `bots_telemetry_event_limit` (default 32, clamped 1–64): shared event allowance per one-second window. Excess events are dropped, never queued.
- `bots_perf_tactical_budget` (default 12): shared cover/flank search allowance per one-second window; 0 disables the limit. Denied searches return no goal and existing fallback logic applies.
- `bots_perf_diag` (default 0): emits `BWPERF` allowed/dropped counters every 60 seconds. These are counts, not CPU timings.

`BWEVENT|1|map|gametype|time_ms|damage_or_death|attacker_id|victim_id|callback_damage|distance` records are separate from sample telemetry. Damage is the callback argument, not verified applied damage; death records may overlap damage records. Distance is between player origins, not projectile travel distance. Events are lossy and not yet consumed by the training pipeline. Existing archive cleanup does not manage source console logs; configure log rotation on your host. No persistent identifiers are added. Enable only with appropriate player notice.

Benchmark before production deployment. Fixed-window limits do not guarantee frame-time bounds or fairness between bots. No adaptive load detection is included.
