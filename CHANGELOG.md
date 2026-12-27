# Changelog

## Beta candidate (unreleased)

- Add optional single-bot decision capture, per-profile analytics and matched frame-time checks.
- Add portable runtime packaging, installation and rollback documentation, configuration presets and cross-platform Python CI.
- Remove the standalone management application, agent, installers, scheduling and experimental admin adapters. Bot Warfare remains standalone; central management belongs to HiveOps.
- Add a dedicated-server configuration example and standalone installation instructions.
- Add allowlisted runtime packaging of reviewed aggregate prelearned profiles, with no training data or checkpoints.
- Enable human perception, fairness and skill-scaled awareness by default on unset DVARs; preserve explicit compatibility settings.
- Apply current weapon and skill range limits both during target acquisition and during infantry player engagement.
- Runtime compatibility and performance comparison remain release gates.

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
