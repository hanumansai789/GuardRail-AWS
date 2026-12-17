# Day 7: Email Alerts, the Verify Step and the Full-Loop Tests

**Date:** 17 Dec 2026 (all log times in UTC; IST = UTC + 5:30)
**Project:** GuardRail AWS: An Event-Driven Self-Healing and Automated Incident Response Platform for EC2 Workloads
**Phase:** 4 (Incident automation): VERIFY, AUDIT and NOTIFY completed and measured
**Rule used all day:** plan first, approval request, then apply. Nothing was applied without "Approve".

> Only facts confirmed with output are written as facts. Not-confirmed items are in section 15. No secrets, account IDs or email addresses are in these notes.

---

## 1. Objectives
1. Finish the failed email subscription from Day 6 and confirm it.
2. **Test 04:** prove that GuardRail restarts the app, **saves an incident record** and **emails** you.
3. Add a **VERIFY** step: the Lambda reads the Run Command result to prove the app is healthy.
4. **Test 05:** prove a verified recovery (`verify: verified_ok`).
5. Save everything to Git and bring the Version 5 policy text into the repo copy.

## 2. Pre-reading
- **VERIFY:** after an action, check that it really worked. "Command sent" is not "problem fixed".
- **Timeout (Lambda):** the maximum run time. If the function takes longer, AWS stops it.
- **Format check vs real check:** a regular expression proves an email address *looks* valid, not that it is *correct*.

**Telugu:** మందు ఇచ్చాను అనడం వేరు, రోగి కోలుకున్నాడని చూడటం వేరు. VERIFY అంటే రెండో దాన్ని చేయడం.

## 3. Work completed (confirmed)
| # | What | Evidence |
|---|---|---|
| 1 | Server had run unattended for 4 days; the alarm was `OK` when you came back | alarm table screenshot |
| 2 | State list showed the table, policy and topic, and **no** subscription, as expected | state list screenshot |
| 3 | **Typo caught:** the address typed ended with `.com.com`; the loose format check had printed `True` | terminal screenshot |
| 4 | Fixed the address, new plan: `Plan: 1 to add, 0 to change, 0 to destroy.` (only the subscription) | plan screenshot |
| 5 | Applied: `Apply complete! Resources: 1 added, 0 changed, 0 destroyed.` | apply screenshot |
| 6 | Table `ACTIVE`; Lambda `Active` and `Successful`; SNS showed a long subscription ID (you had clicked Confirm) | verify screenshot |
| 7 | Git: `9878ed6` (handler, `audit_notify.tf`, `incident.tf`) | `git log` |
| 8 | **Test 04** (numbers in section 8) | email record, Lambda log, journal |
| 9 | Test 04 report committed | commit `5b1f293` |
| 10 | New handler with VERIFY: dry-run output correct (`verify: dry_run_not_checked`) | pasted output |
| 11 | Terraform: Lambda `timeout 10 -> 30` and a new read permission. Plan: 1 to add, 1 to change, 0 to destroy. Applied after approval | `Apply complete! Resources: 1 added, 1 changed, 0 destroyed.` |
| 12 | `30 Successful Active`; the role has 3 inline policies (`guardrail-audit-notify`, `guardrail-read-command-result`, `guardrail-run-restart-document`) | pasted output |
| 13 | **Test 05** (numbers in section 8) | journal and email record |
| 14 | Verify code, Terraform and Test 05 report committed | commit `8fae8d1` |
| 15 | Version 5 statements added to the repo policy file: `JSON_OK`, no 12-digit or key hits, both statement names found (lines 5 and 21) | pasted output |
| 16 | Free plan status you reported: **159 credits and 18 days** | your message |

## 4. Theory
### 4.1 Why the typo got through
The check `^[^@\s]+@[^@\s]+\.[^@\s]+$` only needs an `@` and a dot. `name@gmail.com.com` matches it. A stricter check (`@gmail\.com$`) caught it. **Lesson:** for anything that sends mail, read the value back and prove it by receiving the message.

### 4.2 The email contains the whole incident record
The Lambda publishes the record as JSON to the SNS topic, so the email body is the evidence: alarm name, instance, decision, action, verify result, command ID, timestamps.

### 4.3 How VERIFY works
1. The Lambda sends the restart command and gets a `CommandId`.
2. Every 2 seconds, up to 15 seconds, it calls `get_command_invocation`.
3. `Success` means the runbook's last step (the health check) passed, so the record says `verified_ok`.
4. `Failed`, `TimedOut` or `Cancelled` becomes `verify_failed_...`. If nothing conclusive arrives, `verify_timeout_...`.

### 4.4 Why `recorded_at` marks the proof time
`build_record` runs **after** the verify step, so `recorded_at` is a close (not exact) marker of when the app was confirmed healthy.

### 4.5 Timeout sizing
Test 04 used 7.7 s of a 10 s timeout. Verifying can add up to 15 s, so the timeout went to 30 s. Size it from measured runs plus margin, not "as big as possible".

## 5. Practical steps (summary in order)
1. Check what exists (`terraform state list`, alarm state), set the email variable, run the stricter check.
2. New plan, filter, apply, verify table and Lambda, confirm the email.
3. Commit the pending work.
4. Test 04: stop the app, hands off, collect journal, Lambda log and the email.
5. Replace the handler with the verify version, run it in dry run.
6. Edit Terraform (timeout and new read policy), plan, approve, apply, verify.
7. Test 05: same test, the email should say `verified_ok`.
8. Write the reports and commit. Add the Version 5 text to the repo policy file.

## 6. Commands and code
### 6.1 Resume commands (PowerShell, per window; variables are lost when a window closes)
```powershell
cd D:\GuardRail-AWS\terraform
$env:AWS_PROFILE = "guardrail-deployer"
$env:TF_VAR_alert_email = "<your address, typed by you>"
$env:TF_VAR_alert_email -match '^[^@\s]+@gmail\.com$'      # stricter check, expect True
terraform plan "-out=guardrail.tfplan"
terraform show -no-color guardrail.tfplan | Select-String "will be created|will be updated|must be replaced|will be destroyed|Plan:"
terraform apply guardrail.tfplan
```

### 6.2 Verify what exists (read-only)
```powershell
$acct = aws sts get-caller-identity --query Account --output text
aws sns list-subscriptions-by-topic --topic-arn "arn:aws:sns:ap-south-1:${acct}:guardrail-alerts" --query "Subscriptions[].[Protocol,SubscriptionArn]" --output table
aws dynamodb describe-table --table-name guardrail-incidents --query "Table.[TableName,TableStatus]" --output table
aws lambda get-function-configuration --function-name guardrail-incident-handler --query "[Timeout,LastUpdateStatus,State]" --output text
aws iam list-role-policies --role-name guardrail-incident-lambda-role --output text
```

### 6.3 The Terraform changes for VERIFY
In `incident.tf`, inside the Lambda resource: `timeout = 30` (was 10). At the end of `remediation.tf`:
```hcl
resource "aws_iam_role_policy" "incident_lambda_read_result" {
  name = "${var.project_name}-read-command-result"
  role = aws_iam_role.incident_lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "ReadRestartCommandResult"
      Effect   = "Allow"
      Action   = "ssm:GetCommandInvocation"
      Resource = "*"
    }]
  })
}
```
`"*"` was used because it was not confirmed that AWS lets this read action be narrowed. It is read-only.

### 6.4 The final handler: `lambda/incident_handler.py`
```python
"""GuardRail incident handler: decide, restart, verify, record, alert."""
import json
import logging
import os
import time
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

EXPECTED_ALARM = os.environ.get("EXPECTED_ALARM", "guardrail-app-process-down")
RUNBOOK_NAME = os.environ.get("RUNBOOK_NAME", "guardrail-restart-app")
INCIDENT_TABLE = os.environ.get("INCIDENT_TABLE", "guardrail-incidents")
ALERT_TOPIC_ARN = os.environ.get("ALERT_TOPIC_ARN", "")
VERIFY_SECONDS = int(os.environ.get("VERIFY_SECONDS", "15"))


def parse_event(event):
    detail = event.get("detail", {})
    state = detail.get("state", {})
    try:
        dims = detail["configuration"]["metrics"][0]["metricStat"]["metric"]["dimensions"]
    except (KeyError, IndexError, TypeError):
        dims = {}
    return {
        "alarm_name": detail.get("alarmName"),
        "state": state.get("value"),
        "alarm_time": state.get("timestamp"),
        "instance_id": dims.get("InstanceId") if isinstance(dims, dict) else None,
    }


def decide(info):
    if info["alarm_name"] != EXPECTED_ALARM:
        return "ignore_unknown_alarm"
    if info["state"] != "ALARM":
        return "ignore_not_in_alarm"
    if not info["instance_id"]:
        return "reject_missing_instance_id"
    return "restart_app"


def send_restart_command(instance_id):
    import boto3

    ssm = boto3.client("ssm")
    response = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName=RUNBOOK_NAME,
        TimeoutSeconds=60,
    )
    return response["Command"]["CommandId"]


def verify_command(instance_id, command_id):
    import boto3

    ssm = boto3.client("ssm")
    deadline = time.time() + VERIFY_SECONDS
    status = "Pending"
    while time.time() < deadline:
        time.sleep(2)
        try:
            result = ssm.get_command_invocation(CommandId=command_id, InstanceId=instance_id)
            status = result["Status"]
        except Exception as exc:
            code = getattr(exc, "response", {}).get("Error", {}).get("Code", type(exc).__name__)
            status = "Error_" + code
        if status == "Success":
            return "verified_ok"
        if status in ("Failed", "TimedOut", "Cancelled"):
            return "verify_failed_" + status
    return "verify_timeout_" + status


def build_record(info, decision, action, command_id, verify, error, request_id):
    return {
        "incident_id": f"{info['instance_id']}#{info['alarm_time']}",
        "alarm_name": info["alarm_name"],
        "instance_id": info["instance_id"],
        "alarm_time": info["alarm_time"],
        "decision": decision,
        "action": action,
        "verify": verify,
        "command_id": command_id,
        "error": error,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "request_id": request_id,
    }


def save_record(record):
    import boto3

    boto3.resource("dynamodb").Table(INCIDENT_TABLE).put_item(Item=record)


def send_alert(record):
    if not ALERT_TOPIC_ARN:
        return "no_topic_configured"
    import boto3

    subject = f"GuardRail: {record['action']} / {record['verify']} on {record['instance_id']}"[:100]
    boto3.client("sns").publish(
        TopicArn=ALERT_TOPIC_ARN,
        Subject=subject,
        Message=json.dumps(record, indent=2),
    )
    return "sent"


def lambda_handler(event, context):
    info = parse_event(event)
    decision = decide(info)
    logger.info("incident=%s decision=%s", json.dumps(info), decision)
    if decision != "restart_app":
        return {"decision": decision}

    dry_run = os.environ.get("DRY_RUN", "false").lower() == "true"
    request_id = getattr(context, "aws_request_id", "local-test")
    command_id = "none"
    error = "none"
    verify = "not_run"

    if dry_run:
        action = "dry_run_no_command_sent"
        verify = "dry_run_not_checked"
    else:
        try:
            command_id = send_restart_command(info["instance_id"])
            action = "restart_command_sent"
        except Exception as exc:
            action = "restart_failed"
            error = str(exc)[:200]
            logger.error("restart command failed: %s", exc)
        if action == "restart_command_sent":
            try:
                verify = verify_command(info["instance_id"], command_id)
            except Exception as exc:
                verify = "verify_error"
                error = str(exc)[:200]
                logger.error("verify failed: %s", exc)
    logger.info("action=%s verify=%s", action, verify)

    record = build_record(info, decision, action, command_id, verify, error, request_id)

    if dry_run:
        recorded = "dry_run_nothing_saved"
        alert = "dry_run_nothing_sent"
    else:
        try:
            save_record(record)
            recorded = "saved"
        except Exception as exc:
            recorded = "save_failed"
            logger.error("save failed: %s", exc)
        try:
            alert = send_alert(record)
        except Exception as exc:
            alert = "send_failed"
            logger.error("alert failed: %s", exc)
    logger.info("recorded=%s alert=%s", recorded, alert)

    return {
        "decision": decision,
        "action": action,
        "verify": verify,
        "recorded": recorded,
        "alert": alert,
        "record": record,
    }


if __name__ == "__main__":
    import sys

    os.environ["DRY_RUN"] = "true"
    with open(sys.argv[1], encoding="utf-8") as f:
        sample_event = json.load(f)
    print(json.dumps(lambda_handler(sample_event, None), indent=2))
```
Local test (forces dry run, so it cannot call AWS): `python lambda\incident_handler.py tests\sample_alarm_event.json`

### 6.5 Git commands used
```powershell
Select-String -Path terraform\*.tf -Pattern "@"       # must print nothing (no email in code)
git add lambda/incident_handler.py terraform/remediation.tf terraform/incident.tf docs/test-reports
git commit -m "Add verify step to incident handler and test 05 report"
git push
git --no-pager log --oneline -3
```

## 7. Explanations (important parts)
- `time.sleep(2)` inside the loop: the command needs a moment to run before its result exists.
- `Error_` + code: an error reading the result is **saved in the record** (for example `Error_AccessDeniedException`) instead of being hidden.
- `[:100]` on the subject: SNS limits the subject to 100 characters.
- `$sub = ...; get-subscription-attributes --subscription-arn $sub`: stores the subscription ID in a variable. If `$sub` is empty, the command fails with `ParamValidation`.
- Lambda `timeout = 30`: worst case about 4 s (boto3) + 2.4 s (send) + 15 s (verify) is about 22 s, which fits.

## 8. Expected outputs and what you actually got
### Test 04 (full loop, single run, UTC)
| Event | Time | Seconds after T0 |
|---|---|---|
| App stopped (T0, journal) | 10:16:18 | 0 |
| Alarm fired (`alarm_time` in the record) | 10:19:10.219 | **172** |
| Lambda START | 10:19:10.644 | |
| boto3 loaded | 10:19:14.769 | |
| `action=restart_command_sent` | 10:19:17.217 | 179 |
| App service started (journal) | 10:19:17 | **179** |
| `recorded=saved alert=sent` | 10:19:18.369 | 180 |

- Lambda duration 7743.80 ms (billed 7833 ms). The email arrived at 3:49 PM IST (10:19 UTC) and contained the full record. Alarm to restart command: about 7.0 s.
- The email arrival time is only known to the minute, so the exact alert delay is not measured.

### Test 05 (verified recovery, single run, UTC)
| Event | Time | Seconds after T0 |
|---|---|---|
| App stopped (T0, journal) | 10:40:16 | 0 |
| Alarm fired | 10:44:10.219 | **234** |
| App service started (journal) | 10:44:17 | 241 |
| Verified healthy (`recorded_at`) | 10:44:21.48 | **about 245** |

- Record: `action: restart_command_sent`, `verify: verified_ok`, `error: none`.
- Alarm to verified recovery: **11.3 s**. Detection is about **95%** of the total.

### Detection time over all runs (Tests 01 to 05)
164 s, 178 s, 173 s, 172 s, 234 s. **Range 164 to 234 s, median 173 s.** The cause of the slower 234 s run is not established. A possible reason is where the stop lands relative to the agent's 60-second sampling, which can shift detection by a whole period. Report the range, not one number.

## 9. Errors and fixes
| Error | Cause | Fix |
|---|---|---|
| Address ended `.com.com`, yet the check printed `True` | The loose format check only needs `@` and a dot | Retyped, used the stricter `@gmail\.com$` check |
| `aws sns get-subscription-attributes ... ParamValidation` | `$sub` was empty (the line that fills it was not run first) | Run the `$acct` and `$sub` lines first. Harmless, nothing changed |
| Plan paste was cut off ("1 to destro") | Terminal copy was partial | The count was still correct; the apply-time filter re-checked the plan |

## 10. Architecture after Day 7 (core loop complete)
```
CloudWatch Agent -> metric -> Alarm (ALARM)
  -> EventBridge rule -> Lambda guardrail-incident-handler (timeout 30 s)
       1. decide
       2. SendCommand: guardrail-restart-app -> Systems Manager -> EC2 (restart + health check)
       3. VERIFY: get_command_invocation until Success (up to 15 s)
       4. record  -> DynamoDB guardrail-incidents
       5. alert   -> SNS guardrail-alerts -> email (confirmed)
```
**Lambda role has 3 inline policies:** run the restart document, write the audit record and publish to the topic, read the command result.

## 11. Real-world use
This is the standard shape of an "incident response bot": detect, act, **prove the action worked**, keep an audit record, tell a human. The verified result lets an on-call person trust the email without logging in, and the audit table supports reviews and post-incident write-ups.

## 12. Interview questions and answers
1. **Why verify an action instead of trusting that it was sent?** A command can run without fixing the problem. Verification turns "we tried" into "we proved it".
2. **How do you measure recovery time honestly?** Use independent timestamps: the service journal for T0 and the incident record and logs for the rest. Report a range over several runs.
3. **Why report a range for detection?** Detection depends on where the failure lands inside the 60-second reporting cycle, so single runs vary (164 to 234 s here).
4. **Why can a format check pass on a wrong value?** It proves the shape, not that the value is real. For emails, the final proof is receiving the message.
5. **How did you size the Lambda timeout?** From measured runs: 7.7 s used of 10 s, plus up to 15 s of verifying, so 30 s with margin.
6. **What does `recorded_at` tell you here?** It is set after the verify step, so it is a close marker of when health was confirmed.
7. **Why a separate `try/except` for save and alert?** One failure must not hide the other result, and neither may delay the restart.
8. **What does your system not cover?** A hung app, a full disk, a dead server, a bad deployment. Each needs its own detection and runbook.
9. **Why was `ssm:GetCommandInvocation` given on `"*"`?** It was not confirmed that AWS allows narrowing it. It is read-only, and the only Run Command document prints a health check.
10. **Why keep a copy of the IAM policy in Git?** The repo shows what is deployed, so the system can be reviewed and rebuilt.

## 13. Quick revision
| Item | One-line answer |
|---|---|
| Test 04 result | Restart, record saved and email sent, with no human |
| Test 05 result | `verify: verified_ok`, alarm to proven recovery 11.3 s |
| Detection range | 164 to 234 s over 5 runs, median 173 s |
| Lambda timeout | 30 s (was 10 s) |
| Extra permission | `ssm:GetCommandInvocation` (read-only) |
| `recorded_at` | Marks (closely) when health was confirmed |
| Email typo lesson | A format check does not prove an address is correct |
| Policy versions | Deployer policy is at 5 of 5 |

## 14. Repetition checklist
- [ ] Resume a project after a break: set `AWS_PROFILE` and `TF_VAR_...` again, check the alarm and the server.
- [ ] Finish a partial apply with a fresh plan.
- [ ] Run Tests 04 and 05 and compute the times from the journal and the record.
- [ ] Explain the VERIFY loop and the timeout sizing.
- [ ] Copy an IAM policy change into the repo and check JSON and secrets.

## 15. Pending (not confirmed when written)
- Commit of the Version 5 policy copy (`git add docs/iam`, the result had not been shown).
- Not seen: the `false` value of `PendingConfirmation` (the subscription ID appeared after you clicked Confirm), the DynamoDB row in the console (the Lambda log says `recorded=saved`), and the Run Command output text.
- Root access key still inactive (by your word) and **not deleted**.
- Credits and days remaining: **159 and 18**, from your message. This is higher than the earlier $142.69, which fits bonus credits for Free Plan activities as far as I know, so spending cannot be worked out from it.
- Day 6 and Day 7 notes need saving to `docs\daily-notes` and committing.

## 16. Next plan
1. Save these notes and push them.
2. **A second failure scenario** beyond a stopped service (for example, a hung app or a blocked port), with measured numbers and a new runbook if needed.
3. **CloudTrail** (an audit trail of AWS actions), then **GitHub Actions with OIDC**, then the README, cost report and resume points.
4. Check the **Billing** page for real costs (EC2, Lambda, SNS, EventBridge).
5. Copy the CloudWatch Agent config from the server into the repo, and plan automated server setup so destroy and rebuild is possible.
