# Bot Warfare Manager — desktop and remote agent (Phase 15G–15H preview)

This overlay includes the earlier manager core and workflow. The game runtime is unchanged. The desktop is a native Python/Tk application; it is not yet a standalone executable or MSI installer. Python 3.9+ with Tk is required. Linux distributions may package Tk separately (for example python3-tk). PyTorch is optional and only required when training.

## Desktop

Windows: double-click `launch-manager.cmd` from the development checkout, or run:

```powershell
.\.venv\Scripts\python.exe -m manager desktop
```

Linux desktop: `sh launch-manager.sh` or `python3 -m manager desktop`.

Choose an existing private manager workspace, register an IW4x directory containing userraw, or create a training-only workspace. Keep manager data outside the game and Git checkout and protect it with account permissions. Setup does not edit the game. The desktop runs the existing CLI locally in background workers, rather than implementing a second installer. Use trusted runtime and policy ZIPs only. Embedded package hashes check consistency, not publisher identity.

The Overview tab shows runtime file detection, observed policy, telemetry totals and per-cohort counts. Runtime has install, deploy, preset, and rollback controls. The game must be stopped manually before these operations. The Learning tab imports frozen archives, collects once, trains candidates and packages completed candidates after validation. The Activity tab shows outcomes. Model release requires an explicit click; game deployment is never automatic. Long operations keep the interface responsive but disable further action buttons until completion. Training is foreground-managed by the desktop; closing is blocked until it finishes, and detailed training output remains in the job directory. The desktop does not yet support cancellation, unattended retraining, or automatic game start/stop.

Open map analytics from a local workspace: select optional minimaps, optional learned cohorts, and a local port. The existing dashboard starts on localhost and opens in the default browser. Stop Analytics closes the desktop-owned dashboard and removes its temporary archive snapshot. It also closes on normal application exit. The map archive view is frozen until restarted, while optional live log diagnostics retain their existing behavior. Do not reverse proxy these localhost dashboards to the public internet.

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

Verify the SSH server identity using your normal trusted host-key procedure. In the desktop select Remote agent, enter local forwarded port 8767 and the token. You can forward a different local port if necessary. The client always connects to numeric loopback directly and neither follows redirects nor uses proxy settings.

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

The desktop's Download human archives button fetches a private snapshot from the agent into a new local folder. It includes **only the existing human archive files**, not raw console logs or bot archives. The original files and match identities are preserved; the client validates names, inventory and SHA-256 hashes. Remote transfer is bounded to 32 MiB including packaging, with at most 4,000 files; oversized or empty snapshots fail rather than silently truncate. Keep the data private. Switch to your local offline workspace and use Import historical archives with the downloaded folder and cohort human. Repeated historical imports preserve archive identities and deduplicate identical records. This endpoint does not start the collector. Old archives must be imported into the managed workspace (see MANAGER-WORKFLOW.md) before they are accessible.

## BM3 pilot

Do not migrate or disable your existing BM3 cron jobs merely to try the desktop. First register or reuse a separate managed BM3 workspace and connect a read-only agent; leave the collector and live game settings alone until controlled migration. This may initially show zero managed telemetry. It does not mean the old cron jobs stopped working. Neither this update nor the agent automatically imports legacy archives or removes old files. See the workflow guide for the maintenance boundary.

## API contract for future HiveOps and IW4MAdmin adapters

Version 1, loopback or SSH forwarding only. Every request requires Authorization: Bearer with the agent token. No browser CORS; non-loopback Host and Origin headers are rejected. Use read-only GET /api/v1/status and /api/v1/history. Human export GET /api/v1/human-snapshot returns ZIP with snapshot.json and archive hashes. POST /api/v1/install and /api/v1/deploy accept runtime/policy ZIP bytes; deploy additionally requires X-Influence (0–50). POST /api/v1/configure accepts JSON preset and enable_telemetry. POST /api/v1/rollback accepts JSON transaction. Every mutation requires X-Game-Stopped: yes, a host-local grant, and the existing manager lock. No remote grant endpoint is provided. A rejected or disconnected call requires operator inspection before any retry. The API is an experimental trusted-admin interface; not a multi-tenant or public API.

## Validation and remaining work

Run `python -m unittest manager.test_manager manager.test_lifecycle manager.test_agent -v` or `python tools/release/check.py --node`. The automated tests use temporary game roots and real localhost HTTP connections, including runtime installation/rollback, authenticated maintenance, expiry, invalid uploads, human archive downloads and local desktop client dispatch. They do not test a live game, a real remote SSH connection, a Windows graphical session, or training with PyTorch. The desktop uses Tk; graphical testing must be done on a machine with a display.

HiveOps native integration, IW4MAdmin plugin, desktop packaging/installers, multi-server central management and production hardening remain future phases. No live server or repository remote was changed by preparing this source overlay.
