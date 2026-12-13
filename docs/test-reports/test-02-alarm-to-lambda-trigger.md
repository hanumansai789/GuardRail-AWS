# Test 02: Alarm to Lambda trigger (13 Dec 2026)

## Goal
Show that a real alarm state change triggers the incident handler through EventBridge, and that the handler reads the real event correctly.

## Method
Stopped the app with `sudo systemctl stop guardrail-app`, then read the alarm History, the Lambda log and the systemd journal. Times are UTC.

## Timeline
| Event | Time (UTC) | Source |
|---|---|---|
| App stopped (T0) | 03:08:12 | systemd journal |
| Alarm OK to ALARM | 03:11:10 | CloudWatch alarm history |
| Lambda START | 03:11:10.597 | Lambda log |
| App restored (manual) | 03:16:22 | systemd journal |
| Alarm ALARM to OK | 03:18:10 | CloudWatch alarm history |

## Results
- Detection time: 178 s (about 1 s accuracy, T0 from journal).
- Alarm to Lambda delay: about 0.4 s (event timestamp 03:11:10.221 to Lambda START 03:11:10.597).
- Lambda duration: 2.21 ms. One invocation only.
- Decision logged: restart_app, with the real instance id.
- Real event layout matches the handler's parsing.
- Downtime until manual restore: 490 s. Alarm recovery after restore: 108 s.

## Limits
- Single run. With Test 01 (164 s), detection was 164 to 178 s in two runs.
- The Lambda only logs its decision. No automated recovery exists yet.
- Recovery was manual, so this is not an MTTR result.