# Test 05: Verified recovery (restart, verify, record, email)

Date: 17 Dec 2026. Times in UTC. Single run.

## Method
Stopped the app with `systemctl stop`. Did not restart it by hand. The Lambda now reads the Run Command result (ssm:GetCommandInvocation) after sending the restart.

## Results
| Event | Time (UTC) | Seconds after T0 | Source |
|---|---|---|---|
| App stopped (T0) | 10:40:16 | 0 | systemd journal |
| Alarm OK to ALARM | 10:44:10 | 234 | Incident record (alarm_time) |
| App service started | 10:44:17 | 241 | systemd journal |
| Verified healthy | 10:44:21.5 | 245 | Incident record (recorded_at, set after verify) |

- Record: `action = restart_command_sent`, `verify = verified_ok`, `error = none`.
- Alarm to verified recovery: 11.3 s. Detection is about 95% of the total.
- Detection over five runs (Tests 01 to 05): 164, 178, 173, 172, 234 s. Range 164 to 234 s, median 173 s.

## Limits
- Single run. The cause of the slower detection (234 s) is not established.
- Covers a stopped service only, not a hung app, full disk or dead server.
- `recorded_at` is taken after the verify step, so it is a close, not exact, marker of when health was confirmed.