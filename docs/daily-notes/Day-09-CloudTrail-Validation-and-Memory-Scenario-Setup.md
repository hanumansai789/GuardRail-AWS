# Day 9: CloudTrail trail and log validation, README, memory scenario setup

Date: Saturday 19 Dec 2026 (IST). Project: GuardRail AWS. Region: ap-south-1 (Mumbai).

---

## 1. Objectives
- Create a CloudTrail trail (with log file validation) writing to a private, encrypted S3 bucket, using Terraform.
- Prove the audit log is tamper-evident with `validate-logs`.
- Write a proper README.
- Start scenario 3 (high memory): test-only leak switch, runbook, alarm.

## 2. Pre-reading (explain to a beginner)
- **CloudTrail** records who called which AWS API and when. Event history (90 days) is free; a **trail** copies events to S3 for longer storage.
- **Log file validation** makes CloudTrail write signed "digest" files each hour. The CLI can check that logs were not changed or deleted.
- **Custom metric**: a number we publish ourselves (the CloudWatch Agent publishes memory, disk and process count into the `GuardRail` namespace).

## 3. Work completed
1. Separate IAM policy for CloudTrail permissions (kept apart because the main deployer policy was at its 5-version limit), attached to the deployer user after approval.
2. `cloudtrail.tf`: private encrypted S3 bucket (random suffix), trail with log file validation, bucket policy. Plan: 7 to add. Apply: 7 added.
3. Delivery check: 3 log files and 2 digest files appeared; trail status showed logging with no delivery error.
4. `validate-logs` first failed (missing permission), policy v2 added `cloudtrail:ListPublicKeys`, then it passed: 2/2 digest files valid, 12/12 log files valid.
5. Evidence file `evidence-02-cloudtrail-log-validation.md` committed.
6. Billing page check: USD 0.00 for all services.
7. README written and pushed (architecture diagram, security choices, measured results, limitations).
8. Memory scenario pieces: test-only `/leak` address in the sample app (off unless `APP_ENABLE_LEAK=1`), runbook `relieve-memory.json`, handler table entry, sample event; Terraform alarm and runbook document applied (2 added, 3 changed).
9. First memory test attempt at an 80 percent threshold did not work (see section 10).

## 4. Theory
- Why a trail beats Event history: longer retention, one place, and signed digests.
- Why the bucket must deny public access, encrypt data and accept only the trail's writes over HTTPS.
- Why a fault switch must be off by default and bounded.
- Why the alarm metric and the runbook check must measure the same thing.

## 5. Practical steps (summary)
```powershell
cd D:\GuardRail-AWS\terraform
$env:AWS_PROFILE = "guardrail-deployer"
terraform plan "-out=guardrail.tfplan"      # read the plan first
terraform apply guardrail.tfplan            # only after explicit approval
```
Log validation (filtered so no account ID is printed):
```powershell
$arn = aws cloudtrail describe-trails --trail-name-list guardrail-trail --region ap-south-1 --query "trailList[0].TrailARN" --output text
aws cloudtrail validate-logs --trail-arn $arn --start-time 2026-12-19T02:45:00Z --region ap-south-1 2>&1 | Select-String "^Results|digest files valid|log files valid|INVALID|ERROR"
```

## 6. Commands and code
Trail settings that matter (Terraform): `enable_log_file_validation = true`, `is_multi_region_trail = false`, `include_global_service_events = false`, bucket with public access blocked, AES256 encryption, 365-day expiry, `force_destroy = true`.

Test-only leak (sample app): `/leak?mb=N` holds N megabytes (clamped 0 to 200), only when `APP_ENABLE_LEAK=1`.

## 7. Explanations
- Random suffix on the bucket name: S3 names are global, so the suffix avoids clashes.
- `force_destroy = true`: lets `terraform destroy` empty the bucket (this also deletes stored audit logs).
- Memory used percent in the alarm equals the `used` column of `free -m` divided by total.

## 8. Expected vs actual outputs
| Step | Expected | Actual |
|---|---|---|
| Plan for trail | 7 to add | 7 to add |
| Apply | 7 added | 7 added |
| Trail status | logging, no delivery error | True, None |
| validate-logs | digest and log files valid | 2/2 and 12/12 valid (after policy v2) |
| Memory alarm after apply | OK at low memory | OK at about 24.7 percent |

## 9. Errors and fixes
- `AccessDenied` on `cloudtrail:ListPublicKeys`: added to the CloudTrail policy (v2); validation then passed.
- `cloudwatch:ListMetrics` denied: harmless, not added.
- `InvalidClientTokenId` in a new window: `AWS_PROFILE` not set, so the CLI used the deactivated root key. Fix: set the profile.
- Duplicate `required_providers` block (my mistake): Terraform allows one per module; moved the `random` provider into `versions.tf`.
- Stale `guardrail.tfplan` shown after a failed plan: deleted and re-planned.
- Wrong folder (`No configuration files`) after a garbled `cd`: run Terraform only when the prompt ends with `\terraform>`.
- Alert email typo gave `must be replaced` in the plan; the stop rule saved the subscription. Fix: set the email from `git config user.email` and compare.

## 10. Test attempt 1 (memory), honest record
A threshold of 80 percent is not safely reachable on this 913 MB server with no swap: at 706 MB used (77 percent) only 76 to 88 MB was available, so the safety loop stopped and the alarm did not fire. Decision: lower the threshold to 65 percent and make the runbook check use the same figure as the alarm.

## 11. Architecture
```
EC2 app + CloudWatch Agent -> alarms -> EventBridge -> Lambda -> Run Command runbook -> verify
Lambda -> DynamoDB record + SNS email
CloudTrail trail -> private encrypted S3 bucket (log file validation)
```

## 12. Real-world use
Teams keep an audit trail so that when something is changed, they can prove who did it and that the log was not altered.

## 13. Interview Q&A
- **What does log file validation prove?** Signed digest files let you detect modified or deleted log files.
- **Why a separate IAM policy for CloudTrail?** The main policy hit the managed-policy version limit; separation also keeps permissions easier to review.
- **Why did your first memory test fail?** The threshold was not safely reachable on a small server; I measured, adjusted the threshold and documented it.

## 14. Quick revision
CloudTrail = who did what. Trail + digests = tamper-evident. Private encrypted bucket. Same metric in alarm and runbook. Fault switches off by default.

## 15. Repetition checklist
- [ ] Explain trail vs Event history.
- [ ] Run `validate-logs` yourself and read the result.
- [ ] Explain why 80 percent was unsafe.

## 16. Pending and next plan
Pending: finish memory test with the 65 percent threshold, report, commit. Next: Day 10.
