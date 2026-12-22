# Day 11: Duplicate Prevention, SQS Dead-Letter Queue, Test 10 and the Bug Real AWS Found

Dates: 21-22 Dec 2026 (UTC+05:30 for India; test times below are UTC)
Project: GuardRail AWS (event-driven self-healing and incident response for EC2)
Rule for these notes: only things that were actually confirmed are written here. No secrets, account numbers, e-mail addresses, instance IDs or IP addresses.

---

## 1. Objectives

1. Stop the same fix from running twice when two alarms arrive close together (duplicate prevention).
2. Add a safety net for events the Lambda fails to process (SQS dead-letter queue).
3. Prove duplicate prevention in real AWS (Test 10).
4. Update the README, CI, cost report and test reports so the repository tells the whole story.

## 2. Work completed

| What | Evidence |
|---|---|
| Duplicate prevention written (DynamoDB lock per instance and runbook) with a local test | commits `da5c9a3`, `722077f`; local test printed `ALL_PASS` |
| New deployer policy for SQS created in the console and attached | the Terraform plan succeeded afterwards |
| SQS dead-letter queue and Lambda permission written in Terraform | plan: 2 to add, 1 to change, 0 to destroy; commit `378cffe` |
| DLQ applied after approval | queue exists: True; Lambda dead-letter setting: True |
| Test 10 first attempt found a real bug (`send_alert` missing) | log line `alert failed: name 'send_alert' is not defined` |
| Bug fixed, new safety test added, fix deployed after approval | commit `c6ff77c`; plan 0 to add, 1 to change, 0 to destroy; CI green |
| Test 10 repeated: second alarm skipped, one e-mail, one restart | decision `skip_duplicate_recent_run`; restart count 1 |
| Test 10 report, README rows, CI step committed | CI green |
| Cost report updated (credits, public IPv4 note) and README security bullet clarified | CI green |

## 3. Theory (simple explanations)

**Duplicate alarm problem.** One real failure can fire more than one alarm. Example: if the app process dies, the "process down" alarm and the "app unhealthy" alarm can both fire. Both would trigger the same restart. A restart is safe to repeat, but repeating work is wasteful, and for a less safe fix it could be harmful.

**Idempotency.** An operation is idempotent if doing it twice has the same effect as doing it once. Real incident tools try to be idempotent, or they add a guard so the second call does nothing.

**Lock.** A lock is a small record that says "someone is already doing this." Before running a fix, the Lambda tries to create a lock record. If the record already exists, it skips the fix.

**Conditional write (DynamoDB).** A normal write always succeeds. A conditional write succeeds only if a rule is true. Our rule: write the lock only if no lock exists, or the old lock has expired. DynamoDB checks the rule and does the write in one step, so two Lambdas running at the same time cannot both win.

**Expiry.** The lock has an `expires_at` time (now + 300 seconds). After 5 minutes the lock is treated as gone, so a genuine new failure later is handled again.

**Fail open.** If the lock check itself breaks (for example a DynamoDB problem), we run the fix anyway. A recovery must never be blocked by the safety mechanism.

**Release on failure.** If sending the fix command fails, we free the lock, so a retry is possible and we do not block ourselves for 5 minutes for nothing.

**SQS and dead-letter queue (DLQ).** SQS is a simple message queue. A dead-letter queue is a queue where messages that could not be processed are parked, so they are not lost. Our Lambda is started by EventBridge asynchronously. If the Lambda fails to process an event even after its automatic retries, the event goes to the DLQ for a human to look at.

**Public IPv4 address.** Our server sits in a public subnet so the Systems Manager agent can reach AWS without a NAT Gateway (which costs extra). It therefore has a public IPv4 address. It is still not reachable from the internet, because the security group has no inbound rules.

## 4. Step-by-step practicals (what we did, in order)

1. **Wrote the lock logic** in `lambda/incident_handler.py`: `acquire_lock`, `release_lock`, `skip_duplicate`, plus a check before sending the runbook command. Lock lifetime is `LOCK_SECONDS = 300`.
2. **Wrote `tests/test_duplicate.py`**, a local test with a fake AWS client. Six checks: first alarm runs the runbook, a duplicate is skipped, the skip is recorded, no e-mail for a skip, a lock error does not block recovery, a failed send releases the lock.
3. **Hit problems patching the handler** (see section 8), fixed them, and committed (`722077f`). CI was red in between.
4. **Found the deployer user had no SQS permission** (`AccessDenied` on `ListQueues`). Created a separate managed policy `guardrail-deployer-sqs-policy` in the console and attached it, limited to queue names starting with `guardrail-`.
5. **Wrote `terraform/dlq.tf`** and added `dead_letter_config` to the Lambda in `incident.tf`. Ran `terraform fmt`, `validate`, then a saved plan.
6. **Plan:** 2 to add (queue, permission), 1 to change (Lambda), 0 to destroy. Waited for the explicit "Approve DLQ apply", then applied the saved plan only.
7. **Test 10, first attempt:** called the Lambda from the console. Recovery worked, but the alert said `send_failed`. No e-mail arrived.
8. **Read the Lambda log in the console** (the deployer user cannot read logs from the command line) and found `name 'send_alert' is not defined`.
9. **Looked at git history** (`git log -S"def send_alert"`) and saw it was added in `ecf5f2c` and removed in `da5c9a3`.
10. **Restored the function** from the last good version with a small script, added `tests/test_functions_exist.py`, ran all checks, committed `c6ff77c`, made a plan (0 to add, 1 to change, 0 to destroy), waited for "Approve", applied.
11. **Test 10, second attempt:** run 1 (first alarm) restarted the app and sent one e-mail; run 2 (second alarm, within 5 minutes) was skipped.
12. **Checked the server:** app active, health ok, one "Started" line in 10 minutes.
13. **Committed** the Test 10 report, README rows, CI step, cost report update and a README security-bullet clarification. CI green each time.

## 5. Full code (the parts written or shown today)

### 5.1 `terraform/dlq.tf`

```hcl
resource "aws_sqs_queue" "incident_dlq" {
  name                      = "${var.project_name}-incident-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true

  tags = {
    Project = var.project_name
  }
}

resource "aws_iam_role_policy" "incident_lambda_dlq" {
  name = "${var.project_name}-send-to-dlq"
  role = aws_iam_role.incident_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "SendFailedEventsToDlq"
      Effect   = "Allow"
      Action   = ["sqs:SendMessage"]
      Resource = aws_sqs_queue.incident_dlq.arn
    }]
  })
}
```

### 5.2 Lambda change in `incident.tf` (the added block and dependency)

```hcl
  dead_letter_config {
    target_arn = aws_sqs_queue.incident_dlq.arn
  }
```

and the Lambda's `depends_on` list also contains `aws_iam_role_policy.incident_lambda_dlq`, so the permission exists before the Lambda uses the queue.

### 5.3 Lock check inside `lambda_handler` (after `verify = "not_run"`)

```python
    if not dry_run:
        try:
            got_lock = acquire_lock(info["instance_id"], runbook)
        except Exception as exc:
            got_lock = True  # fail open: a lock problem must never block a recovery
            logger.error("lock check failed, continuing: %s", exc)
        if not got_lock:
            return skip_duplicate(info, runbook, request_id)
```

and, when sending the command fails, `release_lock(info["instance_id"], runbook)` frees the lock. The lock item is stored in the `guardrail-incidents` table under the key `lock#<instance>#<runbook>` with `expires_at = now + 300`, written with the condition `attribute_not_exists(incident_id) OR expires_at < :now`. The full functions are in `lambda/incident_handler.py`.

### 5.4 `tests/test_functions_exist.py` (the safety test added after the bug)

```python
import ast, builtins, sys
tree = ast.parse(open("lambda/incident_handler.py", encoding="utf-8").read())
have = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
need = ["parse_event", "decide", "send_runbook_command", "verify_command", "build_record", "save_record", "send_alert", "acquire_lock", "release_lock", "skip_duplicate", "lambda_handler"]
missing = [n for n in need if n not in have]
defined = set(dir(builtins))
for n in ast.walk(tree):
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
        defined.add(n.name)
    elif isinstance(n, ast.arg):
        defined.add(n.arg)
    elif isinstance(n, ast.ExceptHandler) and n.name:
        defined.add(n.name)
    elif isinstance(n, (ast.Import, ast.ImportFrom)):
        for a in n.names:
            defined.add((a.asname or a.name).split(".")[0])
    elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
        defined.add(n.id)
called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
undefined = sorted(called - defined)
bad = False
if missing:
    print("FAIL missing functions:", ", ".join(missing)); bad = True
if undefined:
    print("FAIL calls to undefined names:", ", ".join(undefined)); bad = True
if bad:
    sys.exit(1)
print("PASS all required functions exist, no undefined calls")
print("FUNCTIONS_OK")
```

### 5.5 New CI step in `.github/workflows/ci.yml`

```yaml
      - name: Required functions test
        run: python3 tests/test_functions_exist.py
```

### 5.6 SQS deployer policy (shape only)

Two statements: one allowing queue management actions (create, delete, get and set attributes, get URL, tag, untag, list tags) only on queues whose names start with `guardrail-` in the Mumbai region, and one allowing `sqs:ListQueues` on all resources (listing cannot be limited by name). The file is `docs/iam/guardrail-deployer-sqs-policy.json`.

## 6. Code explained

- **`message_retention_seconds = 1209600`** keeps messages in the DLQ for 14 days (14 x 24 x 3600), which is the maximum, so there is time to look at them.
- **`sqs_managed_sse_enabled = true`** encrypts the queue at rest with an AWS-managed key, at no extra setup.
- **The role policy** gives the Lambda only `sqs:SendMessage`, and only on this one queue. It cannot read or delete messages.
- **`depends_on`** makes Terraform create the permission before the Lambda starts using the queue.
- **Fail open** (`got_lock = True` on error) chooses availability of recovery over strictness of the lock.
- **`test_functions_exist.py`** needs no AWS and no imports of the handler. It reads the file as text, lists defined function names, and lists names the code calls. If a called name is defined nowhere, it fails. This catches "I deleted a function by accident" before deployment.

## 7. Outputs (confirmed)

- SQS permission: `AccessDenied` for `ListQueues` before the new policy; the plan worked after attaching it.
- Plan for the DLQ: `Plan: 2 to add, 1 to change, 0 to destroy.`
- After apply: `queue exists: True`; Lambda status `Successful`, dead-letter setting `True`. (The apply summary line itself was not pasted; these two checks confirm the result.)
- Test 10 first attempt (acting as the first call): decision `run_runbook`, action `runbook_command_sent`, verify `verified_ok`, recorded `saved`, alert `send_failed`.
- Log line: `alert failed: name 'send_alert' is not defined`.
- Fix plan: `Plan: 0 to add, 1 to change, 0 to destroy.` (only the Lambda code).
- Test 10 final, run 2: decision `skip_duplicate_recent_run`, action `skipped_duplicate`, verify `not_run`, command id `none`, recorded `saved`, alert `not_sent_duplicate`.
- Server check: `active`, `{"status": "ok"}`, one "Started" line in the last 10 minutes.
- E-mail: one e-mail for the test (the run that acted); none for the skipped run.
- CI: green after the fix commit and after the README, report and cost commits.
- Free Plan page on 22 Dec: 153.36 credits and 14 days left.
- Instance check: t3.micro, running, has a public IPv4 address (not recorded here).

Not captured: the four result lines of run 1 in the final test (the deployer user cannot read the table back, and the console output was not copied). Its effect is shown by the one e-mail, the one restart, and the fact that run 2 was skipped.

## 8. Errors and fixes (the most valuable part)

| # | Problem | Cause | Fix / lesson |
|---|---|---|---|
| 1 | `FAIL duplicate alarm is skipped`, CI red | A first patch of the handler only half-applied (functions added, the lock check missing) | Patch again carefully; always run the test before committing |
| 2 | `SyntaxError` on line 1 of the handler | My patch helper function printed status words and they ended up in the file text | A function that returns text must not also print; check the first lines after any scripted edit |
| 3 | `elseif` not recognised in PowerShell | In pasted PowerShell a `}` followed by a new line ends the `if`; `elseif` must be on the same line | Use separate `if` statements |
| 4 | `AccessDenied` on `sqs:ListQueues` | The deployer user had no SQS permission (least privilege working as designed) | Created a separate managed policy limited to `guardrail-*` queues |
| 5 | Plan skipped twice | My own safety checks (`$sqsOk`, `$edited`) were false | Checks did their job; fix the cause, then plan |
| 6 | `alert: send_failed` in real AWS | `send_alert` had been deleted from the handler by the earlier patch (commit `da5c9a3`) | Restored from the previous good commit; added `test_functions_exist.py` |
| 7 | Local tests passed although the function was missing | The local test replaced `send_alert` with a pretend one | A fake can hide a missing real part; test the real path at least once |
| 8 | `AccessDenied` on `logs:FilterLogEvents` and on DynamoDB read | The deployer user has no log or table read permission (deliberate) | Read the log in the console; do not widen permissions just for convenience |
| 9 | Forgot to copy run 1's result | Process mistake | Wrote it honestly in the Test 10 report as a limit |
| 10 | Secret scan flagged `ci.yml` line 70 | That line is the CI secret scanner's own search pattern, not a key | Checked the line, allowed only that one line, committed |

## 9. Architecture (updated)

```
CloudWatch alarm (4 alarms)
        |
   EventBridge rule
        |  (asynchronous)
   Incident Lambda ----(fails after retries)----> SQS dead-letter queue
        |
   1. decide which runbook (table per alarm)
   2. try to take a lock in DynamoDB (instance + runbook, 5 minutes)
        |-- lock already held --> save "skipped_duplicate" record, stop (no command, no e-mail)
        |-- lock taken or lock error (fail open)
   3. Systems Manager runs the runbook on the instance
   4. verify the command result
   5. save the incident record in DynamoDB, e-mail through SNS
        |
   CloudTrail records every AWS API call (log file validation on)
```

## 10. Real-world use

- **Alert storms:** one outage often triggers many alarms. Incident tools de-duplicate so a human (or an automation) is not flooded or does not repeat work.
- **Idempotency keys and locks** are used everywhere: payment systems, job queues, deployment tools.
- **Dead-letter queues** are standard in event-driven systems so no failed event silently disappears.
- **Fail open versus fail closed** is a real design decision: for self-healing, failing open is usually safer; for payments, failing closed is.

## 11. Interview questions and answers

1. **What problem does your duplicate prevention solve?** One failure can fire several alarms; without a guard the same fix runs twice. I take a short-lived lock in DynamoDB per instance and runbook; the second alarm is skipped and recorded.
2. **Why a conditional write?** It checks and writes in one atomic step, so two Lambdas starting together cannot both take the lock.
3. **Why does the lock expire?** So a real new failure later is handled, and a stuck lock never blocks recovery forever.
4. **What is fail open and why choose it?** If the lock check fails, recovery still runs. A safety feature must not be able to stop the thing it protects.
5. **What does the dead-letter queue do?** It keeps events the Lambda could not process after its automatic retries, so they can be inspected later instead of being lost.
6. **How did you find the missing `send_alert`?** Test 10 in real AWS showed `alert: send_failed`; the Lambda log said the name was not defined; `git log -S` showed the commit that removed it.
7. **Why did your tests not catch it?** The local test used a fake sender. I added a test that reads the code and checks that every required function exists and that no undefined name is called.
8. **Why is the deployer user not allowed to read logs?** Least privilege: it builds infrastructure; reading logs is done in the console. I did not widen permissions for convenience.
9. **Does the server have a public IP? Is that a risk?** Yes, one public IPv4 address, because the subnet is public so Systems Manager works without a NAT Gateway. The security group has no inbound rules, so nothing can connect from the internet.
10. **What are the limits of Test 10?** Events were sent from the Lambda console, not two real alarms; one run; run 1's output lines were not captured; the fail-open and lock-release paths were tested locally only.

## 12. Quick revision

- Duplicate guard = DynamoDB lock item, key `lock#<instance>#<runbook>`, expires in 300 seconds, conditional write.
- Lock error means run the fix anyway (fail open). Failed send means release the lock.
- DLQ = SQS queue for events the Lambda cannot process; encrypted; 14-day retention; Lambda may only send to it.
- Real AWS found a bug that local tests missed. Fake parts hide missing real parts.
- New test checks required functions exist and no undefined calls.
- Public IPv4 exists on the server; no inbound rules; access only through Session Manager.
- Credits on 22 Dec: 153.36, 14 days left; plan ends 3 Jan 2027.

## 13. Repetition checklist (do these again to learn)

- [ ] Explain the lock flow aloud in 1 minute without notes.
- [ ] Open `dlq.tf` and explain each line.
- [ ] Break the handler on purpose (rename `send_alert`) and watch `test_functions_exist.py` fail, then undo.
- [ ] Read the Test 10 report and list its three limits.
- [ ] Answer interview questions 1, 4, 6 and 9 without looking.

## 14. Pending tasks

- Final evidence check and README read-through.
- Decide whether the repository becomes public (only after the final secret scan).
- Final `terraform destroy` before 3 Jan 2027 (needs a fresh, explicit approval); this also ends the cost of the running server.
- Resume update with measured results, the duplicate lock and the dead-letter queue.
- Not confirmed yet: whether the CloudWatch custom-metric free allowance covers the agent and probe metrics, the CloudTrail storage cost, whether the Free Plan covers the public IPv4 hours, the GitHub Collaborators list, and removal of a friend's login on the laptop.

## 15. Next plan

1. Final evidence checklist (README flow, architecture picture, last secret scan, at most three screenshots).
2. Public or private repository decision.
3. Destroy plan and approval (24-26 Dec).
4. Resume update after the project is complete.

## 16. Resume-safe facts (only what was measured or verified)

- Built a duplicate-alarm guard using a DynamoDB conditional-write lock (5-minute window, fail open); verified in AWS that a second alarm for the same instance and runbook was skipped, recorded, and caused no second restart or e-mail.
- Added an SQS dead-letter queue (encrypted, least-privilege send-only permission) for the incident Lambda; confirmed it exists and is attached. The failure path itself was not triggered.
- Found and fixed a regression that only appeared in real AWS (missing function); added a static test so it cannot recur.
- Do not claim: that duplicate prevention was tested with two real simultaneous alarms, that the dead-letter queue has caught a message, or any cost saving.
