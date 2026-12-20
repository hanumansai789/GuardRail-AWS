# Test 09: Hung app (scenario 4 of 8)

Date: 20 Dec 2026 (UTC). Single run; not an average.

## Goal
Show that GuardRail detects an app that is alive but not answering, restarts it, verifies the result, records the incident and emails the owner. The process alarm cannot see this fault.

## Setup
- Health probe on the server: every 30 s it calls the app's /health with a 3 s limit and publishes app_health (1 answered, 0 did not) to the GuardRail namespace. It runs as an unprivileged user from a systemd timer.
- Alarm guardrail-app-unhealthy: Minimum of app_health below 1 for 2 periods of 60 s; missing data ignored.
- Recovery: the existing runbook guardrail-restart-app (restart, then health check).
- Fault: a test-only /hang?seconds=N address in the sample app, off unless APP_ENABLE_LEAK=1 is set. The server handles one request at a time, so a sleeping request blocks /health while the process stays alive.

## Result
| Item | Value |
|---|---|
| Fault started | 10:32:16 UTC (hang of 600 s requested) |
| Health check during the hang | timed out (HEALTH_TIMED_OUT) |
| Alarm time | 10:34:01.696 |
| Fault to alarm | about 105 s |
| App restarted (journal) | 10:34:08 (alarm to restart about 6 s, 1 s resolution) |
| Record saved | 10:34:12.67 (alarm to record 11.0 s) |
| Decision, runbook, action | run_runbook, guardrail-restart-app, runbook_command_sent |
| Verify | verified_ok, error none |
| After | app active, /health ok at 10:34:36 |

## Notes and limits
- One run; detection time depends on how the 30 s probe rhythm lines up with the alarm's one-minute windows, so other runs may be slower. Expect roughly 2 to 4 minutes at worst (an estimate, not measured).
- Journal times have 1 s resolution.
- The process alarm is not designed to see this fault; a crash and a hang are caught by different alarms.
- If the process dies, both alarms can fire and the same restart can run twice. A restart is safe to repeat.
- The frozen request ended with curl exit 52 because the restart cut the connection.

## Cleanup
Test switch removed after the test; /hang returns not found again.
