![Bot Warfare](bw-assets/bw-logo.png)

# IW4x Bot Warfare

An enhanced fork of [IW4 Bot Warfare](https://github.com/ineedbots/iw4_bot_warfare) for [IW4x](https://iw4x.io/). Play multiplayer maps with AI-controlled opponents or teammates, with configurable difficulty, tactical behaviour and optional offline learning.

**Status: pre-release beta candidate.** Dedicated-server testing is underway; local, LAN and private-match performance and compatibility are not yet certified. The new gameplay switches default to off. Normal gameplay does not require Python, Docker, CUDA, telemetry or a trained model.

## What is new

- Bounded navigation and tactical searches, recovery from blocked routes.
- Optional vision cones, reaction delays, attention limits and short-term target memory.
- Personalities, including named assignments, tactical preferences and teamwork.
- Experimental shelter selection and streak-awareness without revealing hidden opponent positions.
- Optional offline behaviour learning using lightweight GSC-readable profiles.
- Local analytics, minimap replays, individual decision traces and performance reports.

## Getting started

1. Install a compatible IW4x client or dedicated server with your own game files.
2. Download the fork's runtime package when published, or build it using [the installation guide](docs/INSTALL.md).
3. Copy only the mod files to your installation, keeping a backup of existing bots and waypoints.
4. Start a private map first. Merge a [configuration preset](config/) into your existing settings rather than replacing your server config.

See [installation and upgrades](docs/INSTALL.md) for Windows, Linux/Wine, private/LAN and dedicated server instructions. Do not mix this fork with another active Bot Warfare installation.

## Configuration

| Preset | Purpose |
| --- | --- |
| [Compatibility](config/compatibility.cfg) | Existing-style gameplay, major experimental switches off |
| [Human-like](config/human-like.cfg) | Experimental new perception and tactics |
| [Performance](config/performance.cfg) | Lower awareness frequency and bounded tactical work |

The in-game menu is opened using Action Slot 2 (default 5). Navigate with WASD and select with Jump (Space). Server owners can use DVARs directly.

[Full configuration reference](docs/CONFIGURATION.md) · [Named personalities and Phase 12](tools/telemetry/PHASE12.md)

## Optional learning and analytics

Telemetry and learning are off by default. Training is performed separately; a trained neural network is not required on the game server. Keep telemetry and player behaviour reports private unless you have appropriate permission to share them.

- [Bot Warfare Manager (desktop and remote agent preview)](docs/MANAGER-DESKTOP.md)
- [Telemetry, retention and learning workflow](docs/LEARNING.md)
- [Live dashboard](tools/telemetry/dashboard/README.md)
- [Minimap setup](tools/telemetry/MINIMAPS.md)
- [Decision replay and benchmarking](docs/DIAGNOSTICS.md)

## Development and release

- [Validation checklist and benchmark protocol](docs/RELEASE.md)
- [Changelog](CHANGELOG.md)
- [Waypoint editor](bw-assets/wpedit.md)
- [Credits and upstream notice](CREDITS.md)

Waypoint files are loaded at runtime from CSV. Preserve your custom routes when upgrading. Contributions should include reproduction steps, IW4x version, map, mode, bot count and relevant diagnostic logs with personal data removed.

This fork builds on the original Bot Warfare and its community contributors. See the credits and upstream notice before redistribution.
