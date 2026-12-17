# Day 6: Recovery Runbook, Automatic Restart and the Audit/Notify Build

**Date:** 13 Dec 2026 (all log times in UTC; IST = UTC + 5:30)
**Project:** GuardRail AWS: An Event-Driven Self-Healing and Automated Incident Response Platform for EC2 Workloads
**Phase:** 4 (Incident automation): REMEDIATE, AUDIT and NOTIFY started
**Rule used all day:** plan first, approval request, then apply. Nothing was applied without "Approve".

> Only facts that were confirmed with output are written as facts. Items I never saw are listed in section 15 as "not confirmed". No secrets, account IDs or email addresses are in these notes.

---

## 1. Objectives
1. Prove that a **real** alarm event reaches the Lambda (Test 02).
2. Write a **recovery runbook** (a Systems Manager document) that restarts the app and checks its health.
3. Let the Lambda run that one runbook only, on the GuardRail server only.
4. Prove **automatic recovery** with nobody at the keyboard (Test 03).
5. Start the **AUDIT** (DynamoDB) and **NOTIFY** (SNS email) parts.

## 2. Pre-reading: the three words you must know
- **Runbook:** a written, repeatable recovery procedure. In AWS Systems Manager it is a *document*.
- **Run Command:** the Systems Manager feature that runs a document on a server with no SSH and no open port.
- **Idempotent:** safe to run twice with the same result. `systemctl restart` is idempotent, which is why it suits automation.

**Telugu:** Runbook అంటే "ఇలా జరిగితే ఇలా చేయాలి" అని రాసిన మరమ్మతు కాగితం. Run Command అంటే ఆ కాగితాన్ని server మీద తనంతట తానే చదివించి అమలు చేయించే పద్ధతి.

## 3. Work completed (confirmed)
| # | What | Evidence |
|---|---|---|
| 1 | **Test 02**: stop 03:08:12, alarm 03:11:10 (178 s), Lambda START 03:11:10.597 (about 0.4 s after the event time), log shows `decision=restart_app` with the real instance ID | Lambda log screenshot, alarm loop |
| 2 | Manual restore 03:16:22, alarm back to OK 03:18:10 | journal, alarm loop |
| 3 | Test 02 report committed | commit `883f65d` |
| 4 | **Deployer policy Version 4** (SSM documents and Lambda inline policy): "denied before, allowed after" proof | `AccessDenied` first, then `InvalidDocument` and `NoSuchEntity` (the success case) |
| 5 | Runbook file `runbooks/restart-guardrail-app.json` valid | `JSON_OK` |
| 6 | Policy v4 and runbook committed | commit `2bddf96` |
| 7 | Handler step 2 (send the restart command, `DRY_RUN` mode) tested locally | `action: dry_run_no_command_sent` |
| 8 | Plan: 2 to add, 1 to change, 0 to destroy. Applied after approval | `Apply complete! Resources: 2 added, 1 changed, 0 destroyed.` |
| 9 | Document `guardrail-restart-app` is `Active`, type `Command`; Lambda `Successful` with `RUNBOOK_NAME` set | verify screenshot |
| 10 | **Test 03**: first automatic recovery (numbers in section 8) | journal, Lambda log, Run Command history, alarm History |
| 11 | Test 03 code and report committed | commit `5d8b2c0` |
| 12 | Handler step 3 (build an incident record, DynamoDB save, SNS alert) tested locally in dry run | `recorded: dry_run_nothing_saved` |
| 13 | Plan for `audit_notify.tf`: 4 to add, 1 to change, 0 to destroy | plan screenshot |
| 14 | **Deployer policy Version 5** (DynamoDB and SNS, names starting `guardrail-`) | `ResourceNotFoundException` and `NotFound` (the success case) |
| 15 | **Partial apply** (see section 9) | error screenshot |

## 4. Theory
### 4.1 Why a custom runbook instead of "run any shell command"
The Lambda's permission can name **one** document and **one** instance. If the Lambda has a bug or is compromised, the worst it can do is run that one restart document on that one server. This is **least privilege**.

### 4.2 Why the runbook ends with a health check
Systems Manager marks a run `Success` or `Failed` by the **last** command's result. `curl -f` fails on an HTTP error, so the run is only `Success` if the app really answers `/health`.

### 4.3 Why do the restart first and the record afterwards
Recovery is urgent. A failure in saving or emailing must never delay it, so each step has its own `try/except`.

### 4.4 DynamoDB and SNS in one line each
- **DynamoDB:** a key-value database with no server to manage. Our table `guardrail-incidents` uses on-demand billing, because traffic is tiny.
- **SNS:** a message service. A *topic* is a mailbox, and a *subscription* is an address listening to it. An email subscription must be **confirmed** by a click, so nobody can sign up someone else's address.

### 4.5 The partial apply lesson
When `terraform apply` fails halfway, Terraform **records what it created**. A new plan then shows only what is left. Never reuse the old saved plan, because it is stale and holds the old values.

## 5. Practical steps (summary in order)
1. Test 02: stop the app, watch the alarm and the Lambda log.
2. Create policy Version 4 in the IAM console, then run the two read-only checks.
3. Write `runbooks/restart-guardrail-app.json`, check it with `python -m json.tool`.
4. Update the handler (restart command), test in dry run.
5. Write `terraform/remediation.tf`, then `terraform plan "-out=guardrail.tfplan"`, filter the plan, ask for approval, `terraform apply guardrail.tfplan`.
6. Test 03: stop the app and keep your hands off.
7. Extend the handler (record and alert), test in dry run.
8. Write `terraform/audit_notify.tf`, add policy Version 5, plan, approve, apply (partial failure).

## 6. Commands and code (reference copies; the repo files are the source of truth)

### 6.1 The runbook: `runbooks/restart-guardrail-app.json`
```json
{
  "schemaVersion": "2.2",
  "description": "Restart the GuardRail sample app and check its health URL",
  "mainSteps": [
    {
      "action": "aws:runShellScript",
      "name": "restartAndCheck",
      "inputs": {
        "runCommand": [
          "systemctl restart guardrail-app",
          "sleep 3",
          "systemctl is-active guardrail-app",
          "curl -fsS http://127.0.0.1:8080/health"
        ]
      }
    }
  ]
}
```

### 6.2 `terraform/remediation.tf`
```hcl
resource "aws_ssm_document" "restart_app" {
  name            = "${var.project_name}-restart-app"
  document_type   = "Command"
  document_format = "JSON"
  content         = file("${path.module}/../runbooks/restart-guardrail-app.json")
  tags            = { Project = var.project_name }
}

resource "aws_iam_role_policy" "incident_lambda_run_restart" {
  name = "${var.project_name}-run-restart-document"
  role = aws_iam_role.incident_lambda.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "RunRestartDocumentOnGuardrailServerOnly"
      Effect   = "Allow"
      Action   = "ssm:SendCommand"
      Resource = [aws_ssm_document.restart_app.arn, aws_instance.app.arn]
    }]
  })
}
```
The Lambda's `environment.variables` in `incident.tf` also gained `RUNBOOK_NAME = aws_ssm_document.restart_app.name`.

### 6.3 `terraform/audit_notify.tf` (reference copy)
```hcl
variable "alert_email" {
  type        = string
  description = "Alert address. Set with TF_VAR_alert_email, never in a file."
}

resource "aws_dynamodb_table" "incidents" {
  name         = "${var.project_name}-incidents"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "incident_id"
  attribute {
    name = "incident_id"
    type = "S"
  }
  tags = { Project = var.project_name }
}

resource "aws_sns_topic" "alerts" {
  name = "${var.project_name}-alerts"
  tags = { Project = var.project_name }
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

resource "aws_iam_role_policy" "incident_lambda_audit_notify" {
  name = "${var.project_name}-audit-notify"
  role = aws_iam_role.incident_lambda.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "dynamodb:PutItem", Resource = aws_dynamodb_table.incidents.arn },
      { Effect = "Allow", Action = "sns:Publish",      Resource = aws_sns_topic.alerts.arn }
    ]
  })
}
```
`incident.tf` also gained `INCIDENT_TABLE` and `ALERT_TOPIC_ARN` in the Lambda's environment variables.

### 6.4 Deployer policy Version 4 statements (names and actions as recorded)
```json
{
  "Sid": "ManageGuardrailSsmDocuments",
  "Effect": "Allow",
  "Action": [
    "ssm:CreateDocument", "ssm:UpdateDocument", "ssm:UpdateDocumentDefaultVersion",
    "ssm:DeleteDocument", "ssm:DescribeDocument", "ssm:GetDocument",
    "ssm:DescribeDocumentPermission", "ssm:AddTagsToResource",
    "ssm:RemoveTagsFromResource", "ssm:ListTagsForResource"
  ],
  "Resource": "arn:aws:ssm:ap-south-1:*:document/guardrail-*"
},
{
  "Sid": "ManageIncidentLambdaInlinePolicy",
  "Effect": "Allow",
  "Action": ["iam:PutRolePolicy", "iam:GetRolePolicy", "iam:DeleteRolePolicy", "iam:ListRolePolicies"],
  "Resource": "arn:aws:iam::*:role/guardrail-incident-*"
}
```
**Honest note:** `iam:PutRolePolicy` on the Lambda's role is a real privilege-escalation path (someone with the deployer's keys could give that role broad powers). It is acceptable here because the deployer has no console access and its key lives only on your PC. Later hardening: a permissions boundary, or GitHub Actions with OIDC so no long-lived key exists.

### 6.5 Deployer policy Version 5 statements
```json
{
  "Sid": "ManageGuardrailDynamoTables",
  "Effect": "Allow",
  "Action": [
    "dynamodb:CreateTable", "dynamodb:DeleteTable", "dynamodb:DescribeTable",
    "dynamodb:UpdateTable", "dynamodb:DescribeContinuousBackups",
    "dynamodb:DescribeTimeToLive", "dynamodb:ListTagsOfResource",
    "dynamodb:TagResource", "dynamodb:UntagResource"
  ],
  "Resource": "arn:aws:dynamodb:ap-south-1:*:table/guardrail-*"
},
{
  "Sid": "ManageGuardrailSnsTopics",
  "Effect": "Allow",
  "Action": [
    "sns:CreateTopic", "sns:DeleteTopic", "sns:GetTopicAttributes", "sns:SetTopicAttributes",
    "sns:ListTagsForResource", "sns:TagResource", "sns:UntagResource",
    "sns:Subscribe", "sns:Unsubscribe", "sns:GetSubscriptionAttributes",
    "sns:ListSubscriptionsByTopic"
  ],
  "Resource": "arn:aws:sns:ap-south-1:*:guardrail-*"
}
```

### 6.6 Useful commands used today
```powershell
terraform plan "-out=guardrail.tfplan"
terraform show -no-color guardrail.tfplan | Select-String "will be created|will be updated|must be replaced|will be destroyed|Plan:"
terraform apply guardrail.tfplan
python -m json.tool runbooks\restart-guardrail-app.json > $null
git --no-pager log --oneline -3
```
```bash
date -u +%T; sudo systemctl stop guardrail-app
sudo journalctl -u guardrail-app --since "15 minutes ago" --no-pager | grep -E "Stopping|Started"
```

## 7. Explanations (line by line, the important ones)
- `systemctl restart guardrail-app`: stop and start the service.
- `sleep 3`: give the app a moment to start before checking it.
- `systemctl is-active guardrail-app`: prints `active` if it is running.
- `curl -fsS http://127.0.0.1:8080/health`: asks the app's health URL. `-f` makes curl **fail** on an HTTP error, `-sS` hides the progress but keeps error text. This is the last command, so it decides the result.
- `Resource = [document arn, instance arn]`: the `SendCommand` permission covers **only** this document and this server.
- `PAY_PER_REQUEST`: no capacity to plan, you pay per use.

## 8. Expected outputs and what you actually got
### Test 03 (first automatic recovery, single run, UTC)
| Event | Time | Seconds after T0 |
|---|---|---|
| App stopped (T0, journal) | 16:53:17 | 0 |
| Alarm OK to ALARM | 16:56:10 | **173** (detection) |
| Lambda decision logged | 16:56:10.581 | |
| boto3 loaded ("Found credentials") | 16:56:14.546 | |
| `action=restart_command_sent` | 16:56:16.878 | about 6.7 s after the alarm |
| App service started (journal) | 16:56:17 | **180** (MTTR to started) |
| Run Command finished, Status `Success`, response code 0 | 16:56:20 | **183** (verified healthy) |
| Alarm back to OK | 16:58:10 | 293 |

- Detection is about **96%** of the recovery time. About 4 s of the Lambda's 7 s was Python loading boto3.
- **Honest label:** a single run. Recovery was done by GuardRail (not systemd's `Restart=always`, which we avoided by using `systemctl stop`).
- Test 02 numbers are in section 3. Detection across Tests 01 to 03: 164 s, 178 s, 173 s.

## 9. Errors and fixes
| Error | Cause | Fix |
|---|---|---|
| `AccessDenied` on `ssm:DescribeDocument` and `iam:GetRolePolicy` before saving Version 4 | The deployer did not have those permissions yet | That was the **expected "before" proof**. After saving Version 4 the same calls returned `InvalidDocument` and `NoSuchEntity` (the "after" proof) |
| **Partial apply**: `aws_sns_topic_subscription.email` failed with `InvalidParameter: Invalid parameter: Email address` (status 400) | `TF_VAR_alert_email` held an invalid value | Created fine: topic, table, inline policy, Lambda update. The failed resource is not in state. Do **not** reuse the old saved plan. Fix the value, make a **new** plan (expect 1 to add), apply again. (Finished on Day 7) |

## 10. Architecture after Day 6
```
CloudWatch Agent -> CloudWatch metric -> Alarm (ALARM)
   -> EventBridge rule -> Lambda guardrail-incident-handler
        1. decide (right alarm? right state? instance ID present?)
        2. SendCommand: document guardrail-restart-app -> Systems Manager -> EC2
        3. build the incident record
        4. DynamoDB PutItem (guardrail-incidents)
        5. SNS Publish (guardrail-alerts) -> email (subscription still missing)
```

## 11. Real-world use
Companies do exactly this for "known, safe" failures: an alarm triggers a pre-approved runbook, and a human is only called when the runbook fails. The audit table answers "what did the automation do, and when?" months later. This is called **auto-remediation with an audit trail**.

## 12. Interview questions and answers
1. **What is a runbook in Systems Manager?** A Command document: a named, versioned set of steps that Run Command runs on managed servers, with access and history through IAM and logs.
2. **Why a custom document instead of letting the Lambda run any command?** Least privilege: the permission covers one document on one instance.
3. **Why end the runbook with a health check?** The run only reports `Success` if the app really answers, so "restart sent" is never mistaken for "recovered".
4. **How did you prove automation, not a human, fixed it?** Three independent records line up: the Lambda log, the Run Command history and the service journal, with no one at the keyboard.
5. **Why report detection and recovery separately?** It shows where the time goes. Here detection was about 96%, so that is where tuning pays off.
6. **What happens when `terraform apply` fails halfway?** State records the resources already created. Fix the cause, make a fresh plan, and apply only what is left. Never reapply the old saved plan.
7. **Why is a "not found" error a pass in a permission test?** It proves authorization succeeded and only the object is missing.
8. **What is the risk of `iam:PutRolePolicy`?** It can be used to give a role more power. Scope it by role-name prefix, and harden later with a permissions boundary or OIDC.
9. **Why does an SNS email subscription need confirming?** It stops anyone from signing up an address that isn't theirs.
10. **What does `Restart=always` not cover?** A hung but running app, a full disk, a dead server. Those need health checks and their own runbooks.

## 13. Quick revision
| Item | One-line answer |
|---|---|
| Runbook | A saved recovery procedure (SSM document) |
| `ssm:SendCommand` scope | One document, one instance |
| Last command of the runbook | `curl -f` health check decides success |
| Detection share of recovery time | About 96% in Test 03 |
| Partial apply fix | New plan, never the old saved one |
| DynamoDB billing | On-demand (`PAY_PER_REQUEST`) |
| SNS email | Must be confirmed by a click |
| Policy version limit | 5 versions, the deployer policy is at 5 of 5 |

## 14. Repetition checklist (do again without help)
- [ ] Create a policy version in the console and prove it with a "denied before, allowed after" test.
- [ ] Write a runbook JSON and validate it with `python -m json.tool`.
- [ ] Plan, filter, approve and apply a saved plan.
- [ ] Run a failure test and compute detection and recovery times from journal and log timestamps.
- [ ] Explain a partial apply and finish it safely.

## 15. Pending at the end of the day (not confirmed when written)
- Email subscription: **not created** (error above).
- Git: handler step 3, `audit_notify.tf` and the `incident.tf` edit were **not committed**.
- Version 5 text was **not yet in the repo copy** of the policy file.
- Not seen: the Run Command **output text** (only `Success` and code 0), the Policy versions tab for v3, v4 and v5, and any current credits figure (last confirmed $142.69 and 23 days on 12 Dec).
- The root access key was said to be inactive (by your word only).

## 16. Next plan
Fix the email value, make a new plan (1 to add), apply, confirm the email, then **Test 04** (record and email). After that, add a **verify step** so the Lambda itself confirms the app is healthy.
