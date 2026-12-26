# Optional HiveOps integration

Bot Warfare is an independent IW4x mod. Every supported gameplay feature, including bundled learned policies, is available without HiveOps. Operators can install manually, use their existing panel and edit the documented game DVARs. IW4MAdmin may continue managing the server independently.

HiveOps is a separate project. Its proposed Bot Warfare integration will own the additional administrative experience: configuration UI, deployment and rollback, fleet management, performance monitoring and aggregate behaviour analytics. None of this is a hard dependency of the game runtime, and no native HiveOps integration is claimed to be available yet.

## Integration boundary for developers

- Install the reviewed loose-userraw runtime ZIP through the existing host deployment mechanism. Verify its manifest, constrain file writes to the registered game root, preserve custom waypoints/server configuration, and back up mod-owned files before upgrades.
- Read and write documented DVARs through the existing authorised server management mechanisms; apply map-initialised features at the appropriate restart boundary. Never silently enable telemetry or change game population, rotation, RCON or game rules.
- Track the public policy ID separately from operator-private candidate IDs. Use policy manifests and observed BWPOLICY load records to verify an active trial, not just configuration values.
- Read opt-in BWDIAG, BWPERF, BWPOLICY and telemetry records through the existing log infrastructure. Keep raw records and analysis reports private; only publish reviewed aggregate preferences.
- Keep collection, scheduling, ingestion, analytics UI, host agent, permissions, authentication, deployment and rollback orchestration in HiveOps itself. The Bot Warfare repository does not ship a separate management implementation or admin plugin.
- Use bounded background work, retain audit history, require operator confirmation for disruptive changes, and avoid training or heavy analytics on live game server CPU. Never automatically promote a model solely on its offline evaluation.

See [installation](INSTALL.md), [configuration](CONFIGURATION.md) and [diagnostics](DIAGNOSTICS.md). The source-only telemetry tools remain useful for development and independent advanced workflows.
