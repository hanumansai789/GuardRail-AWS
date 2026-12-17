# Test 04: Full loop (restart, incident record, email alert)

Date: 17 Dec 2026. Times in UTC. Single run.

## Method
Stopped the app on the server with `systemctl stop`. Did not restart it by hand.

## Results
| Event | Time (UTC) | Seconds after T0 | Source |
|---|---|---|---|
| App stopped (T0) | 10:16:18 | 0 | systemd journal |
| Alarm OK to ALARM | 10:19:10 | 172 | Incident record (alarm_time) |
| Restart command sent | 10:19:17 | 179 | Lambda log |
| App service started | 10:19:17 | 179 | systemd journal |
| Record saved, email sent | 10:19:18 | 180 | Lambda log |

- Detection: 172 s. Alarm to restart command: 7.0 s.
- Lambda run: 7.74 s (about 4.1 s was loading boto3).
- Lambda log shows `recorded=saved alert=sent`.
- The email arrived at 3:49 PM IST (10:19 UTC) and contained the full incident record.
- Detection over four runs: 164, 178, 173, 172 s (range 164 to 178 s).

## Limits
- Single run. Gmail shows email arrival to the minute only, so the exact delay is not measured.
- The runbook health-check result was not inspected in this run.
- The DynamoDB row was confirmed from the Lambda log, not viewed in the console.
- Covers a stopped service only, not a hung app, full disk or dead server.