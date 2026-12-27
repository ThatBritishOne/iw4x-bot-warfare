![Bot Warfare](bw-assets/bw-logo.png)

# IW4x Bot Warfare

An enhanced fork of [IW4 Bot Warfare](https://github.com/ineedbots/iw4_bot_warfare) for [IW4x](https://iw4x.io/). Play multiplayer maps with AI-controlled opponents or teammates, with configurable difficulty, tactical behaviour and reviewed prelearned behaviour profiles.

**Status: pre-release beta candidate.** Dedicated-server testing is underway; local, LAN and private-match performance and compatibility are not yet certified. Fresh installations of a prelearned release use its bundled aggregate policy; explicit game settings take precedence. Human perception, fairness and skill-based awareness default to on; other experimental gameplay switches remain opt-in. Playing requires no Python, Docker, CUDA, telemetry, account or management application.

## What is new

- Bounded navigation and tactical searches, recovery from blocked routes.
- Vision cones, reaction delays, attention limits, weapon-specific engagement ranges and short-term target memory, enabled by default.
- Personalities, including named assignments, tactical preferences and teamwork.
- Experimental shelter selection and streak-awareness without revealing hidden opponent positions.
- Prelearned behaviour using lightweight GSC-readable profiles, when included in a reviewed release.
- Optional advanced diagnostics for developers and server operators.

## Getting started

1. Install a compatible IW4x client or dedicated server with your own game files.
2. Download the fork's runtime package when published, or build it using [the installation guide](docs/INSTALL.md).
3. Copy only the mod files to your installation, keeping a backup of existing bots and waypoints.
4. Start a private map first. Use the in-game menu or your own server configuration. Optional [configuration presets](config/) can be merged into existing settings rather than replacing your server config.

See [installation and upgrades](docs/INSTALL.md) for Windows, Linux/Wine, private/LAN and dedicated server instructions. Do not mix this fork with another active Bot Warfare installation.

## Configuration

| Preset | Purpose |
| --- | --- |
| [Compatibility](config/compatibility.cfg) | Existing-style gameplay, major experimental switches off |
| [Human-like](config/human-like.cfg) | Default perception plus experimental tactics |
| [Performance](config/performance.cfg) | Lower awareness frequency and bounded tactical work |

The in-game menu is opened using Action Slot 2 (default 5). Navigate with WASD and select with Jump (Space). Server owners can use DVARs directly.

[Full configuration reference](docs/CONFIGURATION.md) · [Named personalities and situational intelligence](docs/SITUATIONAL-INTELLIGENCE.md)

## Prelearned bots

Install the runtime ZIP and play. A prelearned release includes aggregate behaviour preferences, not player records or a neural-network checkpoint. No data collection, training, local manager or separate analytics application is required. Telemetry remains disabled by default. The bots still use their navigation and game logic; a learned profile does not magically learn while playing.

## Dedicated servers and HiveOps

Bot Warfare is a standalone mod. Install the same runtime ZIP on Windows, Linux/Wine or through your existing hosting panel. Configure bot count, difficulty, teams, gameplay, personalities and learned influence in your own server configuration; no account, agent, API or HiveOps installation is required. IW4MAdmin and other existing admin tools can continue to run independently.

HiveOps is the planned **optional** management platform for centralised configuration, deployment, monitoring and behaviour analytics. Those additional management features will be developed in HiveOps itself, not in this repository. They are not required for gameplay and are not yet implemented.

See the [dedicated server installation guide](docs/INSTALL.md#dedicated-server-windows-linuxwine-or-a-hosting-panel) and [example server settings](config/server.example.cfg).

## Advanced development

The [private training and evaluation tools](docs/LEARNING.md) remain available from source for advanced operators who want to train their own profiles or reproduce development results. These are not a user-facing learning studio. Do not publish raw player data, model files, console logs or private workspaces.

- [HiveOps integration boundary](docs/HIVEOPS.md) (developer reference)
- [Diagnostics and performance](docs/DIAGNOSTICS.md)

## Development and release

- [Validation checklist and benchmark protocol](docs/RELEASE.md)
- [Changelog](CHANGELOG.md)
- [Waypoint editor](bw-assets/wpedit.md)
- [Credits and upstream notice](CREDITS.md)

Waypoint files are loaded at runtime from CSV. Preserve your custom routes when upgrading. Contributions should include reproduction steps, IW4x version, map, mode, bot count and relevant diagnostic logs with personal data removed.

This fork builds on the original Bot Warfare and its community contributors. See the credits and upstream notice before redistribution.
