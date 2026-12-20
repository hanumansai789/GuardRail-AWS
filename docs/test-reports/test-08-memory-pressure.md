# Test 08: Memory pressure (scenario 3 of 8)

Date: 19 and 20 Dec 2026 (UTC). Single runs; not averages.

## Goal
Show that GuardRail detects high memory, restarts the leaking app, verifies the result, records the incident and emails the owner.

## Setup
- Alarm `guardrail-memory-high` on `mem_used_percent` (Average, 60 s x 2 periods).
- Runbook `guardrail-relieve-memory`: restart the app, check health, check memory used percent.
- Fault: a test-only `/leak?mb=N` address in the sample app, off unless `APP_ENABLE_LEAK=1` is set (enabled only for the test with a temporary systemd drop-in, removed afterwards).
- The alarm metric matches the `used` column of `free -m` (alarm showed 24.7 percent when used was about 220 MB of 913 MB).

## Attempt 1 (19 Dec): threshold 80 percent, not reachable safely
Leaking 500 MB gave 706 MB used (77 percent) with only 76 to 88 MB available. The loop stopped itself (available below 120 MB), the alarm did not fire (below 80 percent) and the app was restarted by hand. Finding: on this 913 MB server with no swap, 80 percent used is not safely reachable. The threshold was lowered to 65 percent.

Also found: the first runbook check computed used percent as (total minus available), which differs from the alarm's metric. It now uses the same `used` figure as the alarm and checks "below 65".

## Attempt 2 (20 Dec): threshold 65 percent
| Item | Value |
|---|---|
| Start | 226 MB used |
| Memory crossed 593 MB (65 percent) | between 09:10:27 and 09:10:30 |
| Loop stopped | 627 MB used (68.7 percent), 155 MB available |
| Alarm time | 09:13:18.156 |
| Fault to alarm | about 168 to 171 s |
| App restarted (journal) | 09:13:25 (alarm to restart about 6.8 s) |
| Record saved | 09:13:31.233 (alarm to record 13.1 s) |
| Decision, runbook, action | run_runbook, guardrail-relieve-memory, runbook_command_sent |
| Verify | verified_ok, error none |
| Email | received 2:43 PM IST |
| After | 212 MB used, 569 MB available, service active |

## Limits
- One run; the fault time is known to about 3 s (loop step time).
- Journal times have 1 s resolution.
- The email subject line was not captured.
- The leak lives inside the sample app, so a restart frees it. A leak in another process would need a different runbook.

## Cleanup
Leak switch removed after the test; `/leak` returns not found again.
