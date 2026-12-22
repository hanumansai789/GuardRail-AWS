# Test 10: Duplicate alarm prevention (DynamoDB lock)

Date: 22 Dec 2026 (UTC times below, India time is UTC+05:30)
Region: ap-south-1 (Mumbai)
Result: PASSED (after one bug was found and fixed during this test)

## Goal

Show that when two alarms for the same instance and the same fix arrive close together, the fix runs only once. The second alarm must be skipped, saved as an audit record, and must not send a second email.

## How the lock works

- Before a runbook runs, the incident Lambda writes a lock item into the `guardrail-incidents` table: `lock#<instance>#<runbook>`, with an expiry of 300 seconds.
- The write is conditional: it succeeds only if no lock exists or the old lock has expired.
- If the lock is already held, the Lambda sends no command and no email, and saves a record with decision `skip_duplicate_recent_run`.
- If the lock check itself fails, the Lambda continues and runs the fix (fail open), so a lock problem can never block a recovery.
- If sending the command fails, the lock is released so a retry is possible.
- The lock is per runbook, so a different runbook for the same instance is never blocked.

## Method

Two test events were made from the sample process-down alarm, for the real instance, differing only in the alarm time (30 seconds apart). They were run from the Lambda console Test tab: first `dup1`, then `dup2` within the 5-minute lock window.

## First attempt: bug found

An earlier run (alarm time 02:00:40, executed at 01:30:26 UTC) acted as the first call. Result:

| Field | Value |
|---|---|
| decision | run_runbook |
| action | runbook_command_sent |
| verify | verified_ok |
| recorded | saved |
| alert | send_failed |

No email arrived. The Lambda log line was: `alert failed: name 'send_alert' is not defined`.

Cause: the patch that added duplicate prevention (commit `da5c9a3`) removed the `send_alert` function from the handler by mistake. Recovery itself still worked, but the email step could not.

Why the local tests did not catch it: the local test replaces the email sender with a pretend function, so a missing real function was never noticed. It showed up only in the real AWS run, which is the reason for this test.

Fix: the function was restored from the last good version, and a new test `tests/test_functions_exist.py` was added. It fails if a required function is missing, or if the code calls a name that is not defined anywhere. The fixed code was deployed with an approved Terraform plan (0 to add, 1 to change, 0 to destroy; only the Lambda code changed).

## Final run (after the fix)

Run 1 (`dup1`, alarm time 03:00:10):

- One email arrived from the `guardrail-alerts` topic.
- The app was restarted once (see the server check below).
- The four result fields of run 1 were not copied from the console, and the deployer user is not allowed to read the table back (DynamoDB read returned AccessDenied), so run 1's saved record was not inspected.

Run 2 (`dup2`, alarm time 03:00:40, executed at 01:49:13 UTC, inside the lock window):

| Field | Value |
|---|---|
| decision | skip_duplicate_recent_run |
| action | skipped_duplicate |
| verify | not_run |
| command_id | none |
| recorded | saved |
| alert | not_sent_duplicate |

No second email arrived.

Server check after both runs:

| Check | Result |
|---|---|
| `systemctl is-active guardrail-app` | active |
| `/health` | `{"status": "ok"}` |
| Restarts ("Started" lines) in the last 10 minutes | 1 |

One restart for two alarms means the second alarm did not trigger a second fix.

## What this proves

- A second alarm for the same instance and runbook inside the lock window is skipped, recorded as an audit entry, and does not send a command or an email.
- Normal recovery still works with the lock in place (restart done, verified, recorded).
- The email alert works after the fix (one email for the run that acted).

## Limits (honest list)

- Events were sent from the Lambda console, not by two real CloudWatch alarms firing together.
- One run only; this is not a statistical result.
- Run 1's exact output lines were not captured. Its effect is shown by the email, the single restart, and the fact that run 2 was skipped, which requires run 1 to have taken the lock.
- The fail-open path (lock check error) and the lock release after a failed command were tested locally with a fake AWS client only, not in AWS.
- The lock window is 5 minutes. After that, a repeated alarm runs the fix again, which is intended.

## Lessons

- A passing local test with a pretend component can hide a missing real one. Test the real path at least once.
- A cheap static test (every required function exists, no undefined calls) catches this class of mistake before deployment.
