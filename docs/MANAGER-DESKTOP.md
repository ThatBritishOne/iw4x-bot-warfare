# Bot Warfare Manager — desktop and remote agent (Phase 15G–15H preview)

This overlay includes the earlier manager core and workflow. The game runtime is unchanged. The manager opens a local browser interface, styled to match the HiveOps design. Python 3.10+ and a modern browser are required; Tk is no longer needed. The source preview is not an MSI installer. PyTorch is optional and only required when training.

## Desktop

Windows: double-click `launch-manager.cmd` from the development checkout, or run:

```powershell
.\.venv\Scripts\python.exe -m manager desktop
```

Linux desktop: `sh launch-manager.sh` or `python3 -m manager desktop`. The process listens only on an ephemeral loopback port. A random session token is passed in the browser URL fragment and kept in that tab’s session storage. Keep the launch URL private; never expose the port or proxy it publicly. Use Exit manager to stop the process and its analytics child, or Ctrl+C in the terminal (active operations are allowed to finish). Closing the browser tab alone does not stop it.

Open **Setup** and choose how to use Bot Warfare:
- **Register IW4x** for local play or a test server. Select the game directory containing userraw.
- **Create learning workspace** to import archives and train separately from the game.
- **Open existing workspace** to reuse your existing manager data.
- **Connect remotely** for an advanced SSH-forwarded agent.

Keep manager data outside the game and Git checkout and protect it with account permissions. Registration does not edit the game. The desktop uses the existing CLI in background workers. Use trusted runtime and policy ZIPs only; package hashes check consistency, not publisher identity.

| Page | Purpose |
| --- | --- |
| Overview | Runtime detection, observed policy, live captured samples and archive counts |
| Game settings | Install/update runtime, choose a preset, optionally enable telemetry, deploy a policy ZIP or roll back |
| Learning | Import archives, train and review candidates, configure optional scheduled learning |
| Analytics | Start and stop a private localhost map dashboard; download remote human archives |
| Servers | Read-only fleet status and integration options |
| Setup | Register, open or switch workspaces; advanced remote connection |
| Activity | Operation results and troubleshooting details |

Game mutations still require explicit confirmation that the game is stopped, and remote mutations also require a host-local grant. Training and scheduling require an offline workspace. Compatibility is the default preset selection; the displayed selection is not a readback of current game configuration. Leaving the telemetry option unchecked preserves existing telemetry settings. Model release and deployment require explicit operator actions. Long operations disable other action buttons; Exit manager is blocked until they finish. Detailed training output remains in the job directory.

For analytics, select optional minimaps and up to four learned cohorts. Leave the selection blank to compare all if four or fewer exist. Click Open dashboard to open the analytics session in a new browser tab. Stop Analytics closes the child and removes its temporary snapshot, and normal desktop exit does the same. Stop analytics before switching workspaces. The archive view is frozen until restarted. Do not reverse proxy these localhost dashboards to the public internet.

For dedicated servers, HiveOps is the intended central management option once native Bot Warfare integration is ready. The standalone manager remains optional and works independently. IW4MAdmin monitoring is experimental. Neither tool is required to play bots.

## Remote agent

The agent runs separately from the collector. It registers one manager workspace and binds strictly to **127.0.0.1**, not a public interface. It implements a bounded, authenticated API for status, history, human archive download and explicitly authorised maintenance. It is not an SSH server, has no shell or arbitrary file endpoints, and cannot control Docker, RCON, HivePanel, or game processes. Do not expose or reverse proxy its port publicly, even behind HTTPS. Use a trusted SSH tunnel.

On a Linux game host, run the agent as the existing non-root account that owns the private manager workspace and has the appropriate access to the game. Example assumes a correctly registered workspace:

```sh
cd /opt/iw4x-bot-warfare
python3 -m manager --data /path/to/private-manager agent --port 8767
```

A token is created in the private data directory at `agent-token`. Read it locally under the correct account (or via privileged administration); paste it only into the desktop client, not into chat or logs. It is distinct from the earlier dashboard API token. To rotate the token stop the agent, delete its token file as the owner, and restart. Existing clients must reconnect. Do not copy a token file into a public directory. No token is stored by the desktop.

For Windows, open a PowerShell window and keep the SSH forwarding session open:

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8767:127.0.0.1:8767 ubuntu@YOUR_SERVER
```

Verify the SSH server identity using your normal trusted host-key procedure. In Setup, under Advanced: remote agent, enter local forwarded port 8767 and the token, then select Connect remotely. You can forward a different local port if necessary. The client always connects to numeric loopback directly and neither follows redirects nor uses proxy settings.

### Persistent Linux service

The existing service installer has a separate agent option (no collector changes).

```sh
python3 -m manager --data /path/to/private-manager service plan --agent
python3 -m manager --data /path/to/private-manager service install --agent
python3 -m manager --data /path/to/private-manager service status --agent
python3 -m manager --data /path/to/private-manager service remove --agent
```

For a system service, root must add `--system-user ACCOUNT`, where ACCOUNT is a real non-root account owning manager.json and the data directory. Include `--agent-port PORT` on all service commands if overriding default 8767. Verify read/write access and directory traversal before enabling; do not change broad ownership or permissions recursively to make it work. User services require the appropriate systemd user session. The agent service does not enable telemetry or start the collector.

### Remote maintenance

By default all mutations are rejected. Locally stop the game, then the operator on the host may allow exactly one action for 30–600 seconds:

```sh
python3 -m manager --data /path/to/private-manager agent-arm deploy --game-stopped --seconds 300
```

Run the command as the same workspace account that runs the agent. Allowed actions: install, deploy, configure, rollback. The agent cannot independently verify game state, so keep the game stopped until completion. The desktop also requires confirmation. A valid request consumes the grant before the transaction; even a failed transaction requires a new grant. Revoke an unused grant via `agent-disarm` in the same workspace. Before restarting the game, verify that the expected operation completed, revoke any unused grant, and inspect transaction history. Never retry blindly after a network interruption: it may have committed before the response was lost. All accepted maintenance attempts write an audit record with body hash, outcome and transaction when available; the audit is bounded by rotation, and underlying transaction records are unchanged.

### Transfer human archives

The desktop's Download human archives button fetches a private snapshot from the agent into a new local folder. It includes **only the existing human archive files**, not raw console logs or bot archives. The original files and match identities are preserved; the client validates names, inventory and SHA-256 hashes. Remote transfer is bounded to 32 MiB including packaging, with at most 4,000 files; oversized or empty snapshots fail rather than silently truncate. Keep the data private. Switch to your local offline workspace and use Import archives with the downloaded folder and cohort human. Repeated historical imports preserve archive identities and deduplicate identical records. This endpoint does not start the collector. Old archives must be imported into the managed workspace (see MANAGER-WORKFLOW.md) before they are accessible.

## BM3 pilot

Do not migrate or disable your existing BM3 cron jobs merely to try the desktop. First register or reuse a separate managed BM3 workspace and connect a read-only agent; leave the collector and live game settings alone until controlled migration. This may initially show zero managed telemetry. It does not mean the old cron jobs stopped working. Neither this update nor the agent automatically imports legacy archives or removes old files. See the workflow guide for the maintenance boundary.

## API contract for future HiveOps and IW4MAdmin adapters

Version 1, loopback or SSH forwarding only. Every request requires Authorization: Bearer with the agent token. No browser CORS; non-loopback Host and Origin headers are rejected. Use read-only GET /api/v1/status and /api/v1/history. Human export GET /api/v1/human-snapshot returns ZIP with snapshot.json and archive hashes. POST /api/v1/install and /api/v1/deploy accept runtime/policy ZIP bytes; deploy additionally requires X-Influence (0–50). POST /api/v1/configure accepts JSON preset and enable_telemetry. POST /api/v1/rollback accepts JSON transaction. Every mutation requires X-Game-Stopped: yes, a host-local grant, and the existing manager lock. No remote grant endpoint is provided. A rejected or disconnected call requires operator inspection before any retry. The API is an experimental trusted-admin interface; not a multi-tenant or public API.

## Validation and remaining work

Run `python -m unittest manager.test_manager manager.test_lifecycle manager.test_agent manager.test_desktop_ui -v` or `python tools/release/check.py --node`. The automated tests use temporary game roots and real localhost HTTP connections, including runtime installation/rollback, authenticated maintenance, expiry, invalid uploads, human archive downloads and local desktop client dispatch. They do not test a live game, a real remote SSH connection, the Windows browser rendering, or training with PyTorch. The local HTTP tests cover authentication, origin and host checks, workspace setup, action gating, asset delivery and shutdown. Browser rendering should be verified on Windows.

HiveOps native integration, validation of the experimental IW4MAdmin plugin and desktop packaging/installers, and production hardening remain outstanding. No live server or repository remote was changed by preparing this source overlay.
