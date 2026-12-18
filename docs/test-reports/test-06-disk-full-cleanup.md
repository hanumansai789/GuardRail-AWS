# Test 06: Disk full (alarm, cleanup runbook, verify, record, email)

Date: 18 Dec 2026. Times in UTC. Single run.

## Method
Created a 4800 MB test file in /var/tmp/guardrail-fill on the server (fallocate). Did not delete it by hand. T0 is the time sudo logged the fallocate command (journal), accurate to about 1 s.

## Results
| Event | Time (UTC) | Seconds after T0 | Source |
|---|---|---|---|
| Disk filled (T0) | 02:09:36 | 0 | sudo journal |
| Alarm guardrail-disk-high OK to ALARM | 02:12:20.7 | 165 | Incident record (alarm_time) |
| Cleanup verified | 02:12:29.1 | 173 | Incident record (recorded_at, set after verify) |

- Record: `decision = run_runbook`, `runbook = guardrail-clean-disk`, `action = runbook_command_sent`, `verify = verified_ok`, `error = none`.
- Alarm to verified cleanup: 8.4 s.
- Afterwards: 23% used (1.8G of 8.0G), and no guardrail-fill folder in /var/tmp.
- The email arrived at 7:42 AM IST (02:12 UTC) and contained the full record.
- Earlier rehearsal of the same commands by hand (same file): 85% used before, 23% after.

## Limits
- Single run. Detection (165 s) is one value, not an average.
- This run's own "before" disk reading was not captured; the 85% figure is from the by-hand rehearsal with the same file.
- Email arrival is known to the minute only.
- The runbook removes only a fixed test folder and the package cache. A real disk-full event from another cause would end in verify_failed and a human alert.
- The process alarm was not retested after the handler change in this run.