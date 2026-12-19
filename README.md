# GuardRail AWS

**An Event-Driven Self-Healing and Automated Incident Response Platform for EC2 Workloads**

GuardRail watches an application running on EC2. When something breaks, it **detects** the problem, **decides** which runbook fits, **fixes** it, **verifies** the fix, **records** the incident and **emails** the owner. Every step leaves an audit trail. All infrastructure is written as code (Terraform), and no human logs in to repair anything.

> Status: working end to end for 2 of 8 planned failure scenarios (process down, disk full). Built as a learning and portfolio project in Mumbai (`ap-south-1`).

---

## How it works

```mermaid
flowchart LR
    A["EC2 app<br/>+ CloudWatch Agent"] -->|"metrics every 60 s"| B["CloudWatch alarms<br/>process-down, disk-high"]
    B -->|"state ALARM"| C["EventBridge rule"]
    C --> D["Lambda incident handler<br/>alarm name to runbook table"]
    D -->|"Run Command"| E["Systems Manager runbooks<br/>restart-app, clean-disk"]
    E --> A
    D -->|"reads command result: VERIFY"| E
    D --> F["DynamoDB<br/>incident record"]
    D --> G["SNS email alert"]
    H["CloudTrail trail<br/>log file validation"] --> I["Private encrypted S3 bucket"]
    J["GitHub Actions CI<br/>no AWS keys"] -.->|"fmt, validate, dry-run, secret scan"| K["Git repository"]
```

**Workflow:** DETECT, INVESTIGATE, DECIDE, REMEDIATE, VERIFY, NOTIFY, AUDIT.

| Step | What happens | AWS service |
|---|---|---|
| Detect | Agent sends process count and disk usage every 60 s; alarms evaluate 2 periods | CloudWatch Agent and Alarms |
| Decide | Lambda maps the alarm name to a runbook; unknown alarms are ignored | EventBridge, Lambda |
| Remediate | Runbook runs on the instance (restart service, or clean files and caches) | Systems Manager Run Command |
| Verify | Lambda reads the command result; the runbook's last command is a health or usage check | Systems Manager |
| Record | One item per incident (alarm, runbook, action, verify result, command ID, times) | DynamoDB |
| Notify | Email with the full incident record | SNS |
| Audit | API calls recorded; logs validated with signed digest files | CloudTrail, S3 |

## Security choices
- **No SSH, no public inbound ports.** The security group has no inbound rules; access is through Session Manager.
- **IMDSv2 required**, encrypted root volume.
- **Least privilege IAM.** The Lambda role may run only the two GuardRail documents, write one table, publish to one topic and read command results. The Terraform deployer is a limited IAM user (no console, no admin), with CloudTrail permissions in a separate policy.
- **No secrets in the repository.** The alert email address is passed as an environment variable at apply time. CI runs with **no AWS credentials** and scans for key patterns.
- **Tamper-evident audit log.** CloudTrail log file validation is on, the bucket blocks public access, is encrypted, and accepts writes only from this trail over HTTPS.
- **Approval before every change.** Every deployment followed: plan, read the plan, explicit approval, apply, verify.

## Measured results
Times are from real runs (UTC), single run each. **A single run is not an average.**

| Test | Scenario | Alarm after the fault | Recovery | Evidence |
|---|---|---|---|---|
| 01 | Process stopped (manual restore) | 164 s | manual | alarm time |
| 02 | Process stopped (Lambda logs only) | 178 s | manual | Lambda log |
| 03 | Process stopped, first automatic restart | 173 s | service started about 180 s after fault | journal and log |
| 04 | Same, plus incident record and email | 172 s | record saved and email sent about 180 s after fault | email, log |
| 05 | Same, plus verify step | 234 s | `verified_ok` about 245 s after fault | incident record |
| 06 | **Disk full (4800 MB test file)** | 165 s | `verified_ok` 8.4 s after the alarm; disk back to 23 percent | incident record, email |
| 07 | Process stopped, retest after per-alarm table | 216 s | `verified_ok` 10.7 s after the alarm | incident record, email |

- **Detection** took 164 to 234 s over six process runs (median about 176 s). Most of it is the metric interval plus two evaluation periods, so it dominates total time.
- **Action after the alarm** took about 6 to 11 s from alarm to verified fix.
- **CloudTrail proof:** the restart command was issued by the Lambda's assumed role (not a person), and its command ID matches the incident record. Log file validation passed for the signed digest files checked so far.
- Reports for each test are in `docs/test-reports/`.

## Repository layout
```
application/   sample app and systemd unit
lambda/        incident handler (Python 3.12)
runbooks/      Systems Manager documents (restart-app, clean-disk)
monitoring/    EventBridge pattern
terraform/     all infrastructure
tests/         sample alarm events
docs/          architecture, daily notes, test reports, IAM policy copies
.github/       CI workflow
```

## Try it safely (no AWS needed)
```powershell
python lambda\incident_handler.py tests\sample_alarm_event.json
python lambda\incident_handler.py tests\sample_disk_alarm_event.json
```
The handler runs in **dry-run mode** locally: it prints the decision and the record it would save, and sends nothing.

## Deploy (needs your own AWS account)
```powershell
cd terraform
$env:AWS_PROFILE = "<your deployer profile>"
$env:TF_VAR_alert_email = "<your address>"
terraform init
terraform plan "-out=guardrail.tfplan"
terraform apply "guardrail.tfplan"
```
Always read the plan before applying. After the first apply, confirm the SNS subscription from your inbox.

## Cost
A t3.micro instance, a few alarms, one small Lambda, a small DynamoDB table, SNS and CloudTrail (first copy of management events is free). On 19 Dec 2026 the Billing page showed `USD 0.00` for every service while on the AWS Free plan. Tagged `Project = guardrail`. Destroy with `terraform destroy` when finished (this also removes the stored audit logs, because the bucket is created with `force_destroy`).

## Limitations (honest list)
- One instance, one region, one run per test; no averages yet.
- Only 2 of 8 planned scenarios are automated.
- Detection time is limited by CloudWatch periods; faster detection would need a shorter agent interval or a different signal.
- CloudTrail covers management events in Mumbai only (no data events, no multi-region trail).
- The deployer's S3 permission is `s3:*` on `guardrail-cloudtrail-*` buckets only, a deliberate trade-off to avoid breaking Terraform.
- CI validates code but does not deploy (a keyless OIDC deploy role is a future step).

## Roadmap
More scenarios (memory, hung application), CI with keyless OIDC for plan-only, server setup through user data so the stack rebuilds from scratch, cost report.

## What I learned
Event-driven design, least-privilege IAM, reading Terraform plans (and stopping when something unexpected appears), measuring instead of guessing, and keeping evidence: logs, records and audit trails.
