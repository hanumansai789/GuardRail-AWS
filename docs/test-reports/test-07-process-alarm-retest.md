# Test 07: Process alarm retest with the per-alarm handler

Date: 18 Dec 2026. Times in UTC. Single run.

## Purpose
After the handler was changed to choose a runbook per alarm (RUNBOOKS table), check that the original stopped-app path still works (regression check).

## Method
Stopped the app with `systemctl stop guardrail-app`. Did not restart it by hand.

## Results
| Event | Time (UTC) | Seconds after T0 | Source |
|---|---|---|---|
| App stopped (T0) | 02:23:34 | 0 | systemd journal |
| Alarm OK to ALARM | 02:27:10.2 | 216 | Incident record (alarm_time) |
| App service started | 02:27:16 | 222 | systemd journal |
| Verified healthy | 02:27:20.9 | 227 | Incident record (recorded_at, set after verify) |

- Record: `decision = run_runbook`, `runbook = guardrail-restart-app`, `action = runbook_command_sent`, `verify = verified_ok`, `error = none`.
- Alarm to verified recovery: 10.7 s.
- Detection for this alarm over six runs (Tests 01 to 05 and 07): 164, 178, 173, 172, 234, 216 s. Range 164 to 234 s, median 175.5 s.

## Limits
- Single run. The cause of the slower detection in the last two runs is not established.
- The email subject line was not captured in the pasted text; the record in the body was.
- Covers a stopped service only.