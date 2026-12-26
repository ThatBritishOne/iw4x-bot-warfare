# Headless integration (advanced / developer only)

HiveOps is the intended central management interface. The standalone desktop/browser manager is retired. No management process, account, training environment or extra application is required by game users. Existing headless tools remain source-only for private operator use and migration. Native HiveOps integration is not yet implemented.

See [headless CLI](MANAGER.md) and [private operator workflow](MANAGER-WORKFLOW.md) for setup and migration. Do not replace BM3’s current collectors until an isolated pilot is validated.

### Read-only integration API

An updated agent creates a separate `monitor-token` in its workspace on startup. Restart an existing agent (not the game) after updating manager source. Copy only this token into a private file readable by the integration process; never share the administrative `agent-token`. Use 0600 on Linux and user-only ACLs on Windows. For different hosts use an existing trusted SSH port forward. Bind locally only; never expose either token or API publicly.

`GET http://127.0.0.1:8767/api/v1/monitor` with Bearer monitor token returns format 1, runtime_present, observed_policy, log_age_seconds, totals and cohorts. No console path, raw telemetry, authorisation grant, or transaction history. A monitoring credential cannot call status/history, snapshot or any mutation endpoint, even when maintenance is armed. Rotate by stopping the agent, removing only its monitor-token as its owner, restarting it and updating the integration. It reflects collected state, not a guaranteed engine heartbeat. A stale log age or missing observations need investigation.

### HiveOps

HiveOps is the planned recommended central management interface for dedicated servers. The fleet CLI and above HTTP endpoint are a working external integration boundary. HiveOps can use either to display per-server runtime, observed policy and archive counts in its existing native UI. Poll every 60 seconds or slower, outside the game-event path, using bounded timeouts and backoff. Do not store the admin token. Native HiveOps implementation is pending access to its repository/API (not available in this session); no server management API or UI is assumed.

### IW4MAdmin

integrations/iw4madmin contains an experimental C# plugin source implementing IW4MAdmin's IPlugin lifecycle. It starts one cancellable background worker (not one per game server), polls a bounded list of agents at 60-second intervals after each pass and logs only changed availability/runtime/policy state. No database, game events, RCON, ML, chat commands, or administrative mutation. Its scope is monitoring, not a native dashboard widget.

Build against the exact target installation's SharedLibraryCore.dll (default target net10.0; adjust only after confirming the host's SDK/runtime/API):
```powershell
dotnet build integrations/iw4madmin/BotWarfareMonitor.csproj -c Release -p:IW4MAdminLib="C:\IW4MAdmin\Lib"
```

Create a private JSON file based on monitor.example.json. Set BW_MONITOR_CONFIG in the IW4MAdmin service environment to its path. If the build succeeds, copy only BotWarfareMonitor.dll from bin/Release/net10.0 into Plugins and restart a test IW4MAdmin instance. Check startup and one-minute status transitions. Disable by removing the environment setting or the plugin DLL while IW4MAdmin is stopped. Do not deploy to your production IW4MAdmin until load/unload and CPU impact are validated. The source was designed against RaidMax/IW4M-Admin's develop IPlugin interface but .NET SDK and your actual host libraries are unavailable here, so no compiled plugin is supplied.

## Verification

Run python tools/release/check.py --node in the full repository. Automated tests exercise scheduling, failure backoff, explicit review, offline-only enforcement, fleet availability and monitor credential isolation over real loopback HTTP. They do not run training with PyTorch, install OS services/tasks, build Windows executables, compile C#, or interact with a live game. Use a separate pilot workspace before migrating BM3.

## Administrative integration (not publicly exposed)

Use separate per-server workspaces. The agent binds to loopback; use authenticated SSH forwarding or a future trusted HiveOps host transport, not a public reverse proxy. Administrative requests use a distinct private agent-token. Do not send it to monitoring-only clients. The game must be stopped and a local operator must explicitly arm exactly one maintenance operation; the agent cannot independently verify process state. Check `python -m manager agent-arm --help` and disarm unused grants before restarting. Inspect transaction status after transport errors instead of blindly retrying. Training and promotion remain explicit offline operations; never trigger live model promotion solely from prediction loss.
