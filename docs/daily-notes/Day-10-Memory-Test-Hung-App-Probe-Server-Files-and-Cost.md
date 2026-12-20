# Day 10: Memory test, hung-app scenario, health probe, server files, CI and cost report

Date: Sunday 20 Dec 2026 (IST; times in tests are UTC). Project: GuardRail AWS.

---

## 1. Objectives
- Finish scenario 3 (memory) with a safe threshold and record Test 08.
- Build scenario 4 (hung app): health probe, new alarm, Test 09.
- Save the server's files in the repo so it can be rebuilt.
- Extend CI, update the README, write the cost report.

## 2. Pre-reading
- **Hung app**: the process is alive but not answering. The process-down alarm cannot see it.
- **Health probe**: a tiny script that asks the app "are you alive?" and publishes 1 or 0 as a metric.
- **systemd timer**: starts a one-shot service on a schedule (like cron, with journal logging).
- **Drift**: the live cloud no longer matches the code in Git.

## 3. Work completed
1. Memory alarm threshold changed to 65 percent and runbook check changed to match; applied after approval (0 added, 2 changed). Test 08 passed.
2. Test 08 report and wiring files committed. Found **drift**: the EventBridge alarm list and the Lambda runbook permission had been applied but not committed; reviewed the diff, committed separately.
3. Hung-app scenario:
   - test-only `/hang?seconds=N` in the app (off unless `APP_ENABLE_LEAK=1`), tested locally, then on the server;
   - `server/health_probe.sh` plus a service and a 30-second timer, installed on the server after approval, manual test run first (exit 0);
   - Terraform alarm `guardrail-app-unhealthy`, handler table entry, EventBridge pattern, sample event; plan 1 to add and 2 to change; applied after approval;
   - Test 09 passed; test switch removed; report committed.
4. Server files saved in `server/`: probe script, probe service and timer, CloudWatch Agent config, app service unit, rebuild guide.
5. CI now also dry-runs the memory and hang samples (run is green).
6. README updated (problem and solution first, results rows 08 and 09, server folder, limitations).
7. Cost report written (credits 159 on 17 Dec, 155 on 20 Dec; Billing shows USD 0.00).

## 4. Theory
- Detection time = probe or agent interval + alarm evaluation periods (two one-minute windows here).
- "Minimum" statistic on a 1/0 metric catches a single failure; "Average" can hide it.
- Missing data is ignored for the health alarm, so a stopped server does not trigger a false restart.
- A restart is **idempotent**: running it twice is safe, so two alarms for one fault are acceptable.

## 5. Practical steps (summary)
Test 08 (memory): leak memory in steps from the server until used memory crossed 65 percent (593 MB), then do nothing and wait for the email.

Test 09 (hang):
```bash
echo "T0 (UTC):"; date -u +%T
curl -s -m 900 "http://127.0.0.1:8080/hang?seconds=600" > /dev/null 2>&1 &
sleep 3
curl -s -m 3 http://127.0.0.1:8080/health || echo HEALTH_TIMED_OUT
```
Then wait for the email, check the journal and health.

## 6. Commands and code
Probe script (`server/health_probe.sh`):
```bash
#!/bin/bash
TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 60")
ID=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id)
if curl -fsS --max-time 3 http://127.0.0.1:8080/health > /dev/null; then V=1; else V=0; fi
aws cloudwatch put-metric-data --region ap-south-1 --namespace GuardRail --metric-name app_health --dimensions InstanceId="$ID" --value "$V"
```
Timer: `OnBootSec=30`, `OnUnitActiveSec=30`, `AccuracySec=1s`. Service: `Type=oneshot`, `User=guardrail`.

Alarm (Terraform): namespace `GuardRail`, metric `app_health`, statistic `Minimum`, period 60, 2 evaluation periods, threshold 1, `LessThanThreshold`, `treat_missing_data = "missing"`.

Handler table entry: `guardrail-app-unhealthy` maps to `guardrail-restart-app` (env `HANG_RUNBOOK_NAME`).

CloudWatch Agent config (`server/cloudwatch-agent.json`): namespace `GuardRail`, 60 s interval, metrics `mem_used_percent`, disk `used_percent` for `/`, and procstat `pid_count` for `/opt/guardrail/app.py`.

## 7. Explanations
- The app uses a single-threaded HTTP server, so one sleeping `/hang` request blocks `/health`, which is exactly the fault we want to simulate.
- The probe runs as an unprivileged user and publishes only one metric.
- No inbound port is opened for the probe; a Lambda outside the VPC could not have reached the server anyway.

## 8. Expected vs actual outputs
| Test | Measure | Result (single run) |
|---|---|---|
| 08 memory | fault to alarm | about 168 to 171 s |
| 08 | alarm to restart | about 7 s |
| 08 | alarm to record | 13.1 s; `verified_ok`; email received |
| 08 | memory after | 627 MB used before, 212 MB after |
| 09 hang | health during hang | timed out |
| 09 | fault to alarm | about 105 s |
| 09 | alarm to restart | about 6 s (1 s resolution) |
| 09 | alarm to record | 11.0 s; `verified_ok`; app healthy at the end |

Single runs, not averages. Hung-app detection depends on how the 30 s probe lines up with the alarm's one-minute windows; other runs may be slower (rough worst case 2 to 4 minutes, an estimate).

## 9. Errors and fixes
- Ran `sudo -u guardrail ...` in the PC PowerShell instead of the server: harmless error from `sudo.exe`. Always check the prompt: `sh-5.2$` is the server, `PS D:\...` is the PC.
- Git drift found by `git diff` (two files applied to AWS earlier but never committed); reviewed and committed separately.
- The first memory attempt used `total minus available` in the runbook check, which differs from the alarm's metric; changed to the `used` column.
- Server `app.py.bak` was overwritten by a second backup; the original is in Git history (a new backup `app.py.bak2` was made before patching).

## 10. Honest limitations
- One instance, one run per test.
- The server setup has not been rebuilt from scratch on a fresh machine.
- If the process dies, both the process alarm and the health alarm can fire and the restart may run twice (safe to repeat).
- Probe metric cost and public IPv4 charge are not yet confirmed.

## 11. Architecture (new parts)
```
app <- probe (30 s) -> CloudWatch metric app_health
alarm guardrail-app-unhealthy (Minimum < 1 for 2 minutes)
  -> EventBridge -> Lambda -> restart runbook -> verify -> DynamoDB + SNS
```

## 12. Real-world use
Health checks (not only process checks) are standard in production: load balancers, Kubernetes probes and uptime monitors all test that the service actually answers.

## 13. Interview Q&A
- **Why is a process check not enough?** A process can be alive but frozen; only a real request proves the service works.
- **Why use Minimum on a 1/0 metric?** One failed probe in a window is enough to notice it.
- **Why save server files in Git?** Reproducibility: monitoring setup becomes reviewed code, not a hidden state on one machine.
- **What is drift?** The live system differs from the code; found here by `git diff` after an apply.
- **How do you report a measured time honestly?** Say it is a single run, state its resolution and explain what affects it.

## 14. Quick revision
Hang = alive but silent. Probe publishes 1/0. Alarm on Minimum. Same restart runbook. Test hook off by default. Save every server file in Git. Report single runs as single runs.

## 15. Repetition checklist
- [ ] Draw the hung-app flow from memory.
- [ ] Explain why the process alarm stays quiet during a hang.
- [ ] Explain detection time = probe interval + two evaluation windows.
- [ ] Run the local dry-run for all four sample events.
- [ ] Read `server/README.md` and say what has not been tested.

## 16. Pending and next plan
Pending: resume bullets and interview pack, confirm public IPv4 and custom-metric cost, final cleanup (stop or `terraform destroy` before 3 Jan, needs fresh approval).
Next: Day 11 notes, final evidence check, resume bullets, destroy plan.
