# GuardRail AWS

**An Event-Driven Self-Healing and Automated Incident Response Platform for EC2 Workloads**

GuardRail watches an application running on EC2. When something breaks, it **detects** the problem, **decides** which runbook fits, **fixes** it, **verifies** the fix, **records** the incident and **emails** the owner. Every step leaves an audit trail. All infrastructure is written as code (Terraform), and no human logs in to repair anything.

> Status: working end to end for 4 failure scenarios (process down, disk full, memory pressure, hung app). Built as a learning and portfolio project in Mumbai (`ap-south-1`). The AWS stack was destroyed on 2 Jan 2027 to stop costs; the evidence is in `docs/`.

---

## Problem
Application failures on cloud infrastructure often depend on manual monitoring, investigation and recovery. This causes delayed detection, slow troubleshooting, inconsistent handling and longer downtime.

## Solution
GuardRail AWS detects EC2 application failures, investigates them, runs approved recovery runbooks, verifies recovery, notifies the team and stores a full audit record.

Workflow: DETECT -> INVESTIGATE -> DECIDE -> REMEDIATE -> VERIFY -> NOTIFY -> AUDIT

## How it works

```mermaid
flowchart LR
    A["EC2 app<br/>+ CloudWatch Agent<br/>+ health probe"] -->|"metrics every 60 s"| B["CloudWatch alarms<br/>process-down, disk-high,<br/>memory-high, app-unhealthy"]
    B -->|"state ALARM"| C["EventBridge rule"]
    C --> D["Lambda incident handler<br/>alarm name to runbook table"]
    D -->|"Run Command"| E["Systems Manager runbooks<br/>restart-app, clean-disk,<br/>relieve-memory"]
    E --> A
    D -->|"reads command result: VERIFY"| E
    D -->|"takes a 5-minute lock, skips duplicates"| F["DynamoDB<br/>incident record + duplicate lock"]
    D --> G["SNS email alert"]
    D -.->|"events it cannot process"| Q["SQS dead-letter queue"]
    H["CloudTrail trail<br/>log file validation"] --> I["Private encrypted S3 bucket"]
    J["GitHub Actions CI<br/>no AWS keys"] -.->|"fmt, validate, dry-run, secret scan"| K["Git repository"]
```

**Workflow:** DETECT, INVESTIGATE, DECIDE, REMEDIATE, VERIFY, NOTIFY, AUDIT.

| Step | What happens | AWS service |
|---|---|---|
| Detect | Agent sends process count, disk and memory every 60 s; a probe reports app health every 30 s; alarms evaluate 2 periods | CloudWatch Agent and Alarms |
| Decide | Lambda maps the alarm name to a runbook; unknown alarms are ignored | EventBridge, Lambda |
| Guard | Before running, Lambda takes a 5-minute lock per instance and runbook in DynamoDB; a second alarm for the same fix is skipped and recorded (if the lock check fails, recovery still runs) | DynamoDB |
| Remediate | Runbook runs on the instance (restart service, clean files and caches, or restart to relieve memory) | Systems Manager Run Command |
| Verify | Lambda reads the command result; the runbook's last command is a health or usage check | Systems Manager |
| Record | One item per incident (alarm, runbook, action, verify result, command ID, times) | DynamoDB |
| Notify | Email with the full incident record | SNS |
| Audit | API calls recorded; logs validated with signed digest files | CloudTrail, S3 |

*Guard* is a safety check inside DECIDE. *Record* (the incident item) and *Audit* (the CloudTrail trail) together make up the AUDIT step. INVESTIGATE is kept light: the Lambda reads the alarm details (alarm name and instance) before it chooses a runbook; it does not run diagnostic commands.

## Security choices
- **No SSH, no public inbound ports.** The security group has no inbound rules; access is through Session Manager. The server does have a public IPv4 address (public subnet, so Systems Manager works without a NAT Gateway), but with no inbound rules nothing from the internet can connect to it.
- **IMDSv2 required**, encrypted root volume.
- **Least privilege IAM.** The Lambda role may run only the three GuardRail documents, write one table, publish to one topic, send failed events to one queue and read command results. The Terraform deployer is a limited IAM user (no console, no admin), with CloudTrail and SQS permissions in separate policies.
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
| 08 | **Memory pressure (alarm at 65 percent)** | about 170 s | `verified_ok`; app restarted about 7 s after the alarm; memory from 627 MB used back to 212 MB | incident record, email |
| 09 | **Hung app (process alive, not answering)** | about 105 s | `verified_ok`; app restarted about 6 s after the alarm | incident record, email |
| 10 | **Duplicate alarm (same fix twice within 5 minutes)** | not applicable (events sent from the Lambda console) | second call skipped (`skip_duplicate_recent_run`), one email, one restart | incident record, email, journal |

- **Detection** took 164 to 234 s over six process runs (median about 176 s). Other scenarios, single runs: disk 165 s, memory about 170 s, hung app about 105 s (the hung-app time depends on how the 30 s probe lines up with the alarm one-minute windows). Most of it is the metric interval plus two evaluation periods, so it dominates total time.
- **Action after the alarm** took about 8 to 13 s from alarm to verified and recorded fix (single runs, tests 05 to 09).
- **CloudTrail proof:** the restart command was issued by the Lambda's assumed role (not a person), and its command ID matches the incident record. Log file validation passed for the signed digest files checked so far.
- Reports for each test are in `docs/test-reports/`.
- **Memory test:** the first attempt with an 80 percent threshold was not safely reachable on this 913 MB server with no swap, so the alarm uses 65 percent. Details are in the Test 08 report.

## Evidence screenshots
Images are cropped and redacted: no account number, e-mail address or instance ID.

![The four GuardRail alarms in CloudWatch, all OK](docs/screenshots/alarms-ok.png)

![Incident e-mail received after an automatic restart (Test 10)](docs/screenshots/alert-email.png)

## Repository layout
```
application/   sample app (test-only fault switches, off by default)
lambda/        incident handler (Python 3.12)
runbooks/      Systems Manager documents (restart-app, clean-disk, relieve-memory)
monitoring/    EventBridge pattern
server/        files that run on the EC2 server (app unit, health probe, agent config, rebuild guide)
terraform/     all infrastructure
tests/         sample alarm events and local tests (duplicate lock, required functions)
docs/          architecture, daily notes, test reports, IAM policy copies
.github/       CI workflow
```

## Try it safely (no AWS needed)
```powershell
python lambda/incident_handler.py tests/sample_alarm_event.json
python lambda/incident_handler.py tests/sample_disk_alarm_event.json
python lambda/incident_handler.py tests/sample_memory_alarm_event.json
python lambda/incident_handler.py tests/sample_hang_alarm_event.json
python tests/test_duplicate.py
python tests/test_functions_exist.py
```
The handler runs in **dry-run mode** locally: it prints the decision and the record it would save, and sends nothing. The two test scripts also need no AWS: `test_duplicate.py` checks the duplicate lock with a fake AWS client, and `test_functions_exist.py` checks that every required function exists.

## Deploy (needs your own AWS account)
```powershell
cd terraform
$env:AWS_PROFILE = "<your deployer profile>"
$env:TF_VAR_alert_email = "<your address>"
terraform init
terraform plan "-out=guardrail.tfplan"
terraform apply "guardrail.tfplan"
```
Always read the plan before applying. After the first apply, confirm the SNS subscription from your inbox. Then set up the server with the steps in `server/README.md` (through Session Manager); until then the alarms stay in INSUFFICIENT_DATA.

## Cost
A t3.micro instance, a few alarms, one small Lambda, a small DynamoDB table, SNS, one SQS dead-letter queue and CloudTrail (first copy of management events is free). The health probe adds one custom metric whose cost has not been checked on the Billing page yet. On 19 Dec 2026 the Billing page showed `USD 0.00` for every service while on the AWS Free plan. The instance has one public IPv4 address; whether the free allowance covers it on this plan is not confirmed. Readings and caveats are in `docs/cost-report.md`. Tagged `Project = guardrail`. Destroy with `terraform destroy` when finished (this also removes the stored audit logs, because the bucket is created with `force_destroy`).

## Limitations (honest list)
- One instance, one region, one run per test; no averages yet.
- Only 4 failure scenarios are automated (process down, disk full, memory pressure, hung app); more were planned but left out.
- Investigation is light: the Lambda reads the alarm details and picks a runbook by alarm name; it does not run diagnostic commands first.
- Detection time is limited by CloudWatch periods; faster detection would need a shorter agent interval or a different signal.
- CloudTrail covers management events in Mumbai only (no data events, no multi-region trail).
- The deployer's S3 permission is `s3:*` on `guardrail-cloudtrail-*` buckets only, a deliberate trade-off to avoid breaking Terraform.
- CI validates code but does not deploy (a keyless OIDC deploy role is a future step).
- The server setup is saved as files in `server/` but has not been rebuilt from scratch on a fresh machine.
- Duplicate runs of the same fix within 5 minutes are skipped by a DynamoDB lock (Test 10). It was tested with events sent from the Lambda console, not two real alarms firing together; the fail-open and lock-release paths were tested locally only. After the 5-minute window the fix runs again, by design.
- An SQS dead-letter queue is attached to the incident Lambda to catch events it fails to process, but that failure path has not been triggered, so it has never held a message.
- The process-down tests stop the service on purpose with `systemctl stop`. The unit has `Restart=always`, so a real crash would be restarted by systemd within about 3 s, before the alarm fires. GuardRail adds value for stopped services (by a person or a failed deploy), hangs, memory and disk problems, and the audit trail.
- The disk runbook removes only a fixed test folder and the package cache.

## Roadmap
Possible next steps: more scenarios (for example a stopped instance), keyless OIDC for a plan-only CI job, server setup through user data so the stack rebuilds from scratch, firing two real alarms at once to test the duplicate lock, and safely triggering the dead-letter queue path.

## What I learned
Event-driven design, least-privilege IAM, reading Terraform plans (and stopping when something unexpected appears), measuring instead of guessing, and keeping evidence: logs, records and audit trails. A real-AWS test also found a bug the local tests missed (a function deleted by an earlier patch, so alert e-mails failed), which led me to add a test that checks every required function exists.

## License
MIT. See the `LICENSE` file.
