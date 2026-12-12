# Test 01: App stopped, alarm detection

- Date: 2026-12-12 (all times UTC)
- Method: manual `sudo systemctl stop guardrail-app` on the EC2 server (Session Manager)
- Alarm: `guardrail-app-process-down` (metric `procstat_lookup_pid_count` below 1 for 2 periods of 60 s; missing data counts as breaching)

| Event | Time (UTC) | Source |
|---|---|---|
| App stopped (T0) | 11:44:26 | systemd journal |
| Alarm OK to ALARM | 11:47:10 | CloudWatch alarm history |
| App restored (manual) | 11:54:00 | systemd journal |
| Alarm ALARM to OK | 11:56:10 | CloudWatch alarm history |

- Detection time: 2 min 44 s (164 s)
- Alarm recovery after manual restore: 2 min 10 s (130 s)

## Notes
- Single run, not an average. More runs are planned.
- Recovery was manual. GuardRail automation (EventBridge, Lambda, SSM) is not built yet.