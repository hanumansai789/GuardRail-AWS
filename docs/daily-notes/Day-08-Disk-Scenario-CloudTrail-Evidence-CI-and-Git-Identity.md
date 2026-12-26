# Day 8: Second Failure Scenario (Disk Full), CloudTrail Evidence, CI and a Git Identity Fix

**Date:** 18 Dec 2026 (all log times in UTC; IST = UTC + 5:30)
**Project:** GuardRail AWS: An Event-Driven Self-Healing and Automated Incident Response Platform for EC2 Workloads
**Phase:** 5 (Failure scenarios, scenario 2 of 8) plus the start of Phase 6 (evidence and CI)
**Rule used all day:** plan first, approval request, then apply. The only AWS change today (disk alarm, document, rule, policy, Lambda) was applied after "Approve".

> Only facts confirmed with output are written as facts. Not-confirmed items are in section 15. No secrets, account IDs or email addresses are in these notes.

---

## 1. Objectives
1. Teach GuardRail a **second problem**: the root disk is 80 percent full or more.
2. Make the Lambda choose the **right runbook per alarm** (one table), so more scenarios can be added easily.
3. **Test 06:** fill the disk, and prove alarm, cleanup, verify and email.
4. **Test 07:** run the process alarm again, to prove the new handler did not break the old scenario.
5. Collect **audit evidence** from CloudTrail that the Lambda role (not a person) acted.
6. Add **CI** (GitHub Actions) with no AWS keys.
7. Fix the **Git identity** problem (commits made under another person's name).

## 2. Pre-reading
- **Runbook:** a saved list of steps that fixes one known problem. Here it is a Systems Manager document.
- **Per-alarm table:** a dictionary in the Lambda: alarm name to runbook name. One handler, many scenarios.
- **treat_missing_data:** what an alarm does when no data arrives. We chose `missing` for the disk alarm so a wrong dimension shows INSUFFICIENT_DATA instead of looking healthy.
- **CloudTrail Event history:** free list of the last 90 days of management events (who called which AWS API).
- **CI (Continuous Integration):** a robot that runs checks on every push. Ours uses no AWS login.
- **Commit author:** every Git commit stores a name and email inside it. GitHub shows that name. It does not come from your GitHub login.

**Telugu:** ఒక alarm కి ఒక "కాగితం" (runbook) జత చేసే పట్టిక ఉంటే, కొత్త సమస్యలను సులభంగా చేర్చవచ్చు.

## 3. Work completed (confirmed)
| # | Item | Proof |
|---|---|---|
| 1 | Disk usage read on the server | `/dev/nvme0n1p1 xfs 8.0G, 2.0G used, 25%` |
| 2 | Cleanup runbook rehearsed by hand | 4800 MB file gave 85 percent and `CHECK_FAILED`; after cleanup 23 percent and `CHECK_PASSED` |
| 3 | Handler updated with a per-alarm table | Both sample events dry-run to the right runbook |
| 4 | Terraform plan, then **Approve**, then apply | `Plan: 2 to add, 3 to change, 0 to destroy`; `Apply complete! Resources: 2 added, 3 changed, 0 destroyed.` |
| 5 | Both alarms OK, document Active, Lambda Successful | CLI outputs |
| 6 | Test 06 (disk full) | alarm 165 s, `verified_ok`, email received |
| 7 | Test 07 (process alarm retest) | alarm 216 s, `verified_ok`, email received |
| 8 | CloudTrail evidence | `SendCommand` by the Lambda role, same command ID as the incident record |
| 9 | CI added | Two green runs in the Actions tab |
| 10 | Git identity fixed and history rewritten | 28 commits under one identity, `git diff` empty, push forced after a backup |

## 4. Theory
**Why one table instead of new code per alarm?** The Lambda gets the alarm name in the event. A table (`alarm name -> runbook`) lets one function handle many alarms. An alarm that is not in the table is ignored on purpose (`ignore_unknown_alarm`).

**Why does the cleanup runbook decide success with its last command?** Run Command reports the exit code of the script. The last command (`test usage -lt 80`) fails if the disk is still 80 percent or more, so the Lambda's verify step reads `Failed`, and the email says `verify_failed`. A human is alerted.

**Why a detection delay of about 3 minutes?** The agent sends a metric every 60 s and the alarm needs 2 periods of 60 s. The Lambda part is about 7 to 11 s (tests 03 to 07). So detection is about 95 percent of the total time.

**What does CloudTrail prove?** It records the *identity* (here an assumed role issued to a Lambda), the API (`SendCommand`) and the exact time. Matching it with the incident record's `command_id` and the systemd journal gives three independent proofs.

**Why does Git show another name?** The name and email come from `git config`, not from the GitHub login. If someone changes the global Git config on a shared laptop, new commits carry their name.

## 5. Practical steps (summary in order)
1. Read the disk (`df -hT /`) on the server (Session Manager).
2. Write `runbooks/clean-guardrail-disk.json` and rehearse by hand (fill with `fallocate`, then clean).
3. Update `lambda/incident_handler.py` (per-alarm table) and add `tests/sample_disk_alarm_event.json`.
4. Dry-run both samples on the PC.
5. Write `terraform/disk.tf`; edit `monitoring/eventbridge-alarm-pattern.json` (two alarm names, replacing the old single line) and `remediation.tf` (add the new document to the policy resource list).
6. `terraform plan`, read it, request approval, **Approve**, apply, verify.
7. Test 06 and Test 07 on the server; copy the evidence; write the reports; commit and push.
8. Read the CloudTrail event; save an ID-free evidence file.
9. Add `.github/workflows/ci.yml`; push; check green.
10. Fix the Git identity; take a backup bundle; rewrite author names; force-push with a lease; verify.

## 6. Commands and code

### 6.1 Disk read and rehearsal (Session Manager, Linux Bash)
```bash
df -hT /
df --output=source,fstype,size,used,avail,pcent /
sudo mkdir -p /var/tmp/guardrail-fill
sudo fallocate -l 4800M /var/tmp/guardrail-fill/test.bin
df -h /
test $(df --output=pcent / | tail -1 | tr -dc 0-9) -lt 80 && echo CHECK_PASSED || echo CHECK_FAILED
sudo rm -rf /var/tmp/guardrail-fill
sudo dnf clean all
df -h /
test $(df --output=pcent / | tail -1 | tr -dc 0-9) -lt 80 && echo CHECK_PASSED || echo CHECK_FAILED
curl -s http://127.0.0.1:8080/health
```
These are also the steps inside `runbooks/clean-guardrail-disk.json` (schema 2.2, one `aws:runShellScript` step named `cleanDiskAndCheck`, last command is the `test ... -lt 80` check).

### 6.2 `terraform/disk.tf` (new)
```hcl
resource "aws_ssm_document" "clean_disk" {
  name            = "${var.project_name}-clean-disk"
  document_type   = "Command"
  document_format = "JSON"
  content         = file("${path.module}/../runbooks/clean-guardrail-disk.json")
  tags            = { Project = var.project_name }
}

resource "aws_cloudwatch_metric_alarm" "disk_high" {
  alarm_name          = "${var.project_name}-disk-high"
  alarm_description   = "Root disk is 80 percent full or more"
  namespace           = "GuardRail"
  metric_name         = "disk_used_percent"
  statistic           = "Average"
  period              = 60
  evaluation_periods  = 2
  threshold           = 80
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "missing"

  dimensions = {
    InstanceId = aws_instance.app.id
    device     = "nvme0n1p1"
    fstype     = "xfs"
    path       = "/"
  }

  tags = { Project = var.project_name }
}
```

### 6.3 Handler changes (key parts of `lambda/incident_handler.py`)
```python
RUNBOOKS = {
    "guardrail-app-process-down": os.environ.get("RUNBOOK_NAME", "guardrail-restart-app"),
    "guardrail-disk-high": os.environ.get("DISK_RUNBOOK_NAME", "guardrail-clean-disk"),
}
```
- `decide()` returns `ignore_unknown_alarm` if the alarm name is not in `RUNBOOKS`, `ignore_not_in_alarm` if the state is not ALARM, `reject_missing_instance_id` if no instance, else `run_runbook`.
- `send_runbook_command(instance_id, runbook)` calls `ssm.send_command` with `TimeoutSeconds=60`.
- The incident record now has a `runbook` field and the decision value `run_runbook`.

### 6.4 Rule pattern (`monitoring/eventbridge-alarm-pattern.json`)
Only this one line changed (the old single-name line was replaced, never duplicated, because JSON cannot repeat a key):
```json
    "alarmName": ["guardrail-app-process-down", "guardrail-disk-high"],
```

### 6.5 Dry-run and plan (PowerShell)
```powershell
cd D:\GuardRail-AWS
python lambda\incident_handler.py tests\sample_alarm_event.json
python lambda\incident_handler.py tests\sample_disk_alarm_event.json
cd terraform
$env:AWS_PROFILE = "guardrail-deployer"
terraform fmt
terraform validate
terraform plan "-out=guardrail.tfplan"
terraform show -no-color guardrail.tfplan | Select-String "will be created|will be updated|must be replaced|will be destroyed|Plan:"
```
After approval:
```powershell
terraform apply guardrail.tfplan
aws cloudwatch describe-alarms --region ap-south-1 --query "MetricAlarms[].[AlarmName,StateValue]" --output table
aws ssm describe-document --name guardrail-clean-disk --region ap-south-1 --query "Document.[Name,Status]" --output text
aws lambda get-function-configuration --function-name guardrail-incident-handler --query "[LastUpdateStatus,State]" --output text
```

### 6.6 CI file `.github/workflows/ci.yml`
```yaml
name: ci

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  checks:
    runs-on: ubuntu-latest
    steps:
      - name: Get the code
        uses: actions/checkout@v4

      - name: Install Terraform
        uses: hashicorp/setup-terraform@v3
        with:
          terraform_version: 1.17.1
          terraform_wrapper: false

      - name: Terraform format check
        working-directory: terraform
        run: terraform fmt -check -recursive

      - name: Terraform validate (no AWS login)
        working-directory: terraform
        run: |
          terraform init -backend=false -input=false
          terraform validate

      - name: Check JSON files are valid
        run: |
          for f in runbooks/*.json monitoring/*.json tests/*.json docs/iam/*.json; do
            python3 -m json.tool "$f" > /dev/null && echo "OK $f"
          done

      - name: Handler dry-run, process alarm
        run: |
          out=$(python3 lambda/incident_handler.py tests/sample_alarm_event.json)
          echo "$out"
          echo "$out" | grep -q '"runbook": "guardrail-restart-app"'

      - name: Handler dry-run, disk alarm
        run: |
          out=$(python3 lambda/incident_handler.py tests/sample_disk_alarm_event.json)
          echo "$out"
          echo "$out" | grep -q '"runbook": "guardrail-clean-disk"'

      - name: Secret scan (access key patterns)
        run: |
          if grep -rEn "(AKIA|ASIA)[0-9A-Z]{16}" --exclude-dir=.git --exclude-dir=.terraform .; then
            echo "Possible AWS key found"; exit 1
          fi
          echo "No key patterns found"
```

### 6.7 Git identity fix (PowerShell)
```powershell
git config --global user.name "hanumansai789"
git config --global user.email "<your own email>"
git config user.name
git config user.email
git bundle create D:\GuardRail-AWS-backup.bundle --all
git bundle verify D:\GuardRail-AWS-backup.bundle
git filter-branch --env-filter $envFilter -- main
git push --force-with-lease origin main
git --no-pager log --format="%ae" | Group-Object | Select-Object Name, Count
git diff <old-head> HEAD --stat
```
`$envFilter` is a small shell script (here-string) that, for commits with the other person's email, sets the author and committer name and email to yours. Dates are not changed. `-- main` rewrites only the branch, so `origin/main` stays as the old copy and `--force-with-lease` can protect you.

## 7. Explanations (important parts)
- **`treat_missing_data = "missing"`:** a wrong dimension would otherwise look healthy. With `missing`, it shows INSUFFICIENT_DATA.
- **`file()` in the document:** the runbook JSON stays in `runbooks/` and Terraform loads it, so the file is tested by CI and by plan.
- **Why the policy list was edited:** the Lambda's inline policy only allowed `SendCommand` on the restart document. The new document's ARN had to be added, or the call would be refused.
- **`--force-with-lease`:** a safe force-push. It refuses if the remote changed after you last looked.
- **Backup bundle first:** `git bundle` stores the whole repo in one file, so a mistake can be undone.

## 8. Expected outputs and what you actually got
| Check | Expected | Actual |
|---|---|---|
| Process sample dry-run | `run_runbook`, `guardrail-restart-app` | Same |
| Disk sample dry-run | `run_runbook`, `guardrail-clean-disk` | Same |
| Plan | `2 to add, 3 to change, 0 to destroy` | Same, after the email value was fixed (see section 9) |
| Alarms after apply | both OK | `guardrail-app-process-down OK`, `guardrail-disk-high OK` |
| Disk document | Active | `guardrail-clean-disk Active` |
| Lambda | Successful, Active | Same |

**Test 06 (disk full, single run):**
- T0 02:09:36 (sudo journal `fallocate` line, about 1 s accuracy).
- Alarm time 02:12:20.694, so **165 s** after T0.
- Record: `run_runbook`, runbook `guardrail-clean-disk`, `runbook_command_sent`, `verified_ok`, `error: none`.
- `recorded_at` 02:12:29.139, so **173 s** after T0. Alarm to verified: **8.4 s**.
- Email received (7:42 AM IST). Afterwards the disk was 23 percent used and the fill folder was gone.
- The run's own "before" `df` line was not captured; the 85 percent figure is from the rehearsal.

**Test 07 (process alarm retest, single run):**
- T0 02:23:34, alarm time 02:27:10.220, so **216 s**.
- Service `Started` 02:27:16; `recorded_at` 02:27:20.911 (about 227 s after T0).
- Runbook `guardrail-restart-app`, `verified_ok`. Alarm to verified: **10.7 s**.

**Detection time over six process-alarm runs:** 164, 172, 173, 178, 216, 234 s. Range 164 to 234 s, median 175.5 s, mean about 189.5 s. The reason for the slower runs is not established.

**CloudTrail (Event history):**
| Field | Value |
|---|---|
| eventTime | 2026-12-18T02:27:16Z |
| eventName | SendCommand (ssm.amazonaws.com) |
| Identity | Assumed role `guardrail-incident-lambda-role`, issued to Lambda `guardrail-incident-handler` |
| userAgent | Boto3, AWS_Lambda_python3.12 |
| documentName | guardrail-restart-app |
| commandId | `35435e81-69a3-49c3-b1aa-d243c7b0ea88` (identical to `command_id` in the Test 07 incident record) |

The call came 5.8 s after the alarm time and matches the systemd `Started` time. The evidence file is `docs/test-reports/evidence-01-cloudtrail-sendcommand.md`.

**CI:** two runs in the Actions tab, both green.

**Git:** 28 commits all under one identity; `git diff` between the old and new head printed nothing; `git status -sb` showed `## main...origin/main`; `git ls-remote` showed the new head `021627b` on GitHub.

## 9. Errors and fixes
| Error | Cause | Fix |
|---|---|---|
| Plan wanted to **replace** the email subscription (`3 to add, 3 to change, 1 to destroy`) | `TF_VAR_alert_email` held the placeholder text copied from a command, not a real address | Stop rule fired, nothing applied. Set the real address, re-plan: `2 to add, 3 to change, 0 to destroy` |
| `Test-Path` printed `False` for `ci.yml` | The file had not been created yet (only `.gitkeep` existed) | Create `ci.yml` in `.github/workflows`, paste, save |
| GitHub showed another person's name on 10 commits | Global Git name and email had been changed on a shared laptop | Set them back; backup bundle; rewrite author names; force-push with a lease |
| `(END)` and `...skipping...` in the paste | `git log` opened the pager | Use `git --no-pager log` or press `q` |
| A pasted CloudTrail record contained the account number and a temporary session key ID | More fields pasted than requested | Paste only requested fields; never put full records in public places |

## 10. Architecture after Day 8
```
EC2 app + CloudWatch Agent
   |  GuardRail metrics every 60 s
   v
CloudWatch alarms: guardrail-app-process-down, guardrail-disk-high
   |  state ALARM
   v
EventBridge rule  ->  Lambda incident handler (timeout 30 s)
                         |  alarm name -> runbook table
                         v
        Systems Manager Run Command (restart-app or clean-disk)
                         |  Lambda reads the result (VERIFY)
                         v
        DynamoDB incident record  +  SNS email  +  CloudTrail audit trail
GitHub Actions CI (no AWS keys) checks Terraform, JSON and the handler on every push
```

## 11. Real-world use
- **Runbook automation:** most operations teams keep one runbook per alert and let a function run it.
- **Evidence:** CloudTrail is how security and audit teams prove which role did what.
- **CI for infrastructure:** `fmt` and `validate` on every push catch mistakes before anyone deploys.
- **Shared machines:** teams set the Git identity per user, and some require signed commits.

## 12. Interview questions and answers
1. **How does one Lambda handle many alarms?** It reads the alarm name from the event and looks up the runbook in a table. Unknown alarms are ignored.
2. **Why `treat_missing_data = missing` for the disk alarm?** Wrong dimensions then show INSUFFICIENT_DATA instead of hiding the mistake.
3. **How do you know the cleanup really worked?** The runbook's last command fails if usage is still 80 percent or more, and the Lambda reads that result (verify step).
4. **How do you prove automation, not a person, acted?** CloudTrail shows an assumed role issued to the Lambda; the command ID matches the incident record and the system log.
5. **Why does CI run `validate` but not `apply`?** Validation is safe and needs no credentials. Apply changes real infrastructure and needs approval and credentials.
6. **Why do commits show a different name?** The name and email are stored from `git config` at commit time, not from the GitHub login.
7. **What is `--force-with-lease`?** A force-push that fails if the remote has changed since you last fetched.
8. **Why make a backup before rewriting history?** A rewrite changes commit IDs; the bundle lets you restore everything.

## 13. Quick revision
- Alarm table: `alarm name -> runbook`.
- Disk alarm at 80 percent, 2 periods of 60 s, missing data stays `missing`.
- Disk recovery: alarm 165 s, verified 8.4 s after the alarm.
- Process alarm range over six runs: 164 to 234 s.
- CloudTrail identity: assumed role issued to the Lambda; same command ID as the record.
- CI: no AWS keys; `fmt`, `validate`, JSON checks, two dry-runs, secret scan.
- Git author comes from `git config`; fix it, back up, rewrite, push with a lease.

## 14. Repetition checklist
- [ ] Run both sample dry-runs and read the `runbook` field.
- [ ] Explain why the policy needed the new document ARN.
- [ ] Read a plan and name the stop rules (`must be replaced`, `will be destroyed`).
- [ ] Find the `SendCommand` event in CloudTrail Event history and match its command ID.
- [ ] Break the CI on purpose (bad format) and fix it.
- [ ] Check `git config user.name` and `user.email` before every work session.

## 15. Pending (not confirmed when written)
- Whether the repo's **Collaborators** list shows anyone besides you.
- Whether the other person's GitHub login was removed from this laptop (Credential Manager and the VS Code account).
- The Test 07 email subject line was not pasted.
- The current Billing page (EC2, Lambda, SNS, EventBridge, DynamoDB, CloudWatch) has not been checked; credits were last seen as 159 and 18 days on 17 Dec.
- Day 6 and Day 7 notes may mention commit hashes that changed after the rewrite.

## 16. Next plan
1. CloudTrail **trail** with log-file validation into a private S3 bucket (needs deployer policy Version 6, which means deleting an old non-default version first, and a full approval request).
2. More failure scenarios (hung app, memory, and so on).
3. Copy the CloudWatch Agent config into the repo and automate server setup.
4. README, architecture diagram, cost report and resume points (reserve the last 3 days).
5. Check Billing.
