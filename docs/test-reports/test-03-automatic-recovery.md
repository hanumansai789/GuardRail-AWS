# Test 03: Automatic recovery (13 Dec 2026)

## Goal
Show that GuardRail detects a stopped app and restarts it with no human action: alarm, EventBridge, Lambda, Systems Manager.

## Method
Stopped the app with `sudo systemctl stop guardrail-app` and did not restart it. Collected the systemd journal, the alarm history, the Lambda log and the Systems Manager command history. Times are UTC.

## Timeline
| Event | Time (UTC) | Source |
|---|---|---|
| App stopped (T0) | 16:53:17 | systemd journal |
| Alarm OK to ALARM | 16:56:10 | CloudWatch alarm history |
| Lambda decision restart_app | 16:56:10.581 | Lambda log |
| Lambda action restart_command_sent | 16:56:16.878 | Lambda log |
| Run Command start | 16:56:17 | Systems Manager command history |
| App started | 16:56:17 | systemd journal |
| Run Command finish (Success, code 0) | 16:56:20 | Systems Manager command history |
| Health check served | 16:56:20 | App log |
| Alarm ALARM to OK | 16:58:10 | CloudWatch alarm history |

## Results
- Detection time: 173 s.
- Alarm to restart command sent: about 6.7 s. Alarm to app running: 7 s.
- MTTR (stop to app started): 180 s. To verified healthy: 183 s.
- Alarm back to OK: 293 s after the stop.
- Detection range over three tests: 164 s, 178 s, 173 s.

## Observations
- Detection is about 96% of the recovery time. Shorter metric interval or fewer evaluation periods would cut it, at the cost of more false alarms and cost.
- About 4 s of the Lambda's time was starting the AWS library. Creating the client once outside the handler would reduce this.

## Limits
- Single run. More runs are planned.
- The Systems Manager output text was not captured (status Success, response code 0).
- Recovery covers a stopped service only. It does not cover a hung app, a full disk or a dead server.