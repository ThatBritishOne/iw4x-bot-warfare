# Learned policy diagnostics and quieter logging

All new options are opt-in, keeping existing servers and log consumers compatible:

| Dvar | Default | Meaning |
| --- | --- | --- |
| bots_policy_diag | 0 | Emit a policy load record and one aggregate record per minute while enabled. |
| bots_policy_id | unlabelled | Operator-supplied experiment label; use letters, numbers, hyphens and underscores. Set before map load. |
| bots_diag_summary | 0 | Aggregate enabled combat, personality and navigation detail into one BWSUMMARY line per minute. 0 restores legacy per-event records. |
| bots_diag_heartbeat_seconds | 5 | Heartbeat output interval (5–60 seconds; rounded up to the next 5-second check). |

Suggested configuration for an existing learned-policy experiment:

```
set bots_policy_diag "1"
set bots_policy_id "v2"
set bots_diag_summary "1"
set bots_diag_heartbeat_seconds "5"
```

If external monitoring allows a longer interval, set bots_diag_heartbeat_seconds
to 30. The watchdog still checks every five game-time seconds and reports
STALL immediately; census and performance reports remain every minute.
Do not change any learned policy, telemetry sampling, perception or bot
difficulty settings during a controlled comparison.

At map load, BWPOLICY|load reports loaded row counts for the global, mode
and map profile files, or missing/invalid. Missing specialist profiles may
be normal and are handled by the original fallback chain.

BWPOLICY|minute reports each of crouch, sprint, ads and turn as
hits,misses,changed. A hit means a valid eligible lookup found a profile; a
miss means an eligible lookup found no profile; a changed value means the
integer blend differed from its conventional input. Early eligibility
returns are excluded. Changed values are not proof that a bot subsequently
executed an action. Scope0=global/class, scope1=mode/class,
scope2=map/class, scope3=global/all. All counters are bounded by the fixed
number of categories and reset every minute. No per-decision logging.
Incomplete windows at map changes are not emitted. If diagnostics are
enabled after load, the load record is not retroactive.

```
python3 tools/telemetry/policy_report.py /path/to/console_mp.log
```

The report separates diagnostic totals by operator ID, map, mode and influence.
The ID is not a verified content hash and is not added to existing training
archives. Keep the same ID, influence and actual manifest/profile files for a
run, and separate telemetry snapshots when changing the model. Restart on
configuration changes to avoid mixed minute windows. Always preserve the
export manifest privately.

Summary mode retains tactical selection and navigation failure counts, but
discards per-event detail and edge IDs. Turn it off for detailed route
failure analysis or tools that consume BWNAV/BWCOMBAT/BWPERSONALITY records.
Raw telemetry, event sampling, performance counters, warnings, script errors
and critical diagnostic lines are unchanged. The game engine may still
emit messages unrelated to Bot Warfare. Filter a viewing stream, not the
raw console log used by the collector, e.g.:

```
tail -F /path/to/console_mp.log | grep --line-buffered -Ei 'BWPOLICY\||BWSUMMARY\||BWPERF\||BWDIAG\||script (compile|runtime) error|uninitialised|unknown function|Com_Error|fatal|overflow'
```

Do not turn off logfile while collecting telemetry. Archive retention is
separate from source log rotation, and rotation must keep complete records
available for collection.

Validation: run python3 -m unittest test_policy_report from tools/telemetry.
After installing the three GSC files, restart a staging/test server, check
script compilation and verify load and minute records. No game assets,
local training data, model weights or server-specific configurations are
included.
