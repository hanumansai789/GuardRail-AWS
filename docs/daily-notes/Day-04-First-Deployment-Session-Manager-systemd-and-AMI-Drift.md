# Day 4: First Deployment, Session Manager, systemd Service and AMI Drift

**Project:** GuardRail AWS (Event-Driven Self-Healing and Automated Incident Response Platform for EC2 Workloads)
**Dates covered:** 10 December 2026 to 11 December 2026
**Region:** ap-south-1 (Mumbai)
**Learner:** Hanuman Sai (4th-year B.Tech CSE)
**Rule used all day:** nothing is created, changed or deleted in AWS without an explicit "Approve".

> Honesty note: only things the learner showed (screenshots) or said are recorded as done. Items marked **(by word only)** were told to me but I never saw the output.

---

## 1. Title, date and scope

Day 4 is the day the project stopped being only code on a laptop. The 11 Terraform resources were deployed to AWS, the server was reached through Session Manager (no SSH), the sample app was installed as a systemd service, and the first failure test (kill the process) was done. In the evening a Terraform plan caught a surprise server replacement, and we fixed it before it did any damage.

---

## 2. Objectives of the day

1. Deploy the 11 planned Terraform resources using a **saved plan**.
2. Prove the server is reachable securely (Session Manager) and hardened (IMDSv2).
3. Put the sample app on the server and run it as a **systemd service** that restarts after a crash.
4. Run the first failure test and record the evidence honestly.
5. Give the server permission to send metrics to CloudWatch (policy attachment).
6. Install the CloudWatch Agent package (not yet configured).

---

## 3. Work completed (confirmed)

| # | Work | Evidence |
|---|---|---|
| 1 | Approved the deployment of exactly 11 resources (10 Dec) | "approve deploy" message |
| 2 | Saved plan with `terraform plan "-out=guardrail.tfplan"` and checked it | Plan screenshot: t3.micro, `http_tokens = "required"`, `encrypted = true`, `volume_size = 8`, `Plan: 11 to add, 0 to change, 0 to destroy` |
| 3 | `terraform apply guardrail.tfplan` succeeded | `terraform state list` screenshot (11 resources + 2 data sources, instance running). The final "Apply complete" line was cut off in the photo |
| 4 | Session Manager terminal opened | `whoami` = `ssm-user`, OS Amazon Linux 2023 |
| 5 | IMDSv2 enforced | Token-less `curl` to the metadata service returned **401** |
| 6 | Sample app copied to `/opt/guardrail/app.py` and tested | 53 lines, `SYNTAX_OK`, `/health` returned `{"status": "ok"}`, `/nothing` returned 404 |
| 7 | systemd service `guardrail-app` created | `active (running)` and `enabled`, PID 59601 |
| 8 | First failure test (`kill -9`) | PID 59601 became PID 59766, service back in about 4 seconds, health OK |
| 9 | Service file and `.gitignore` saved to Git | Commit `9fbf60e` pushed; later notes commit `84b1a2e` |
| 10 | Plan for the CloudWatch policy attachment showed a replacement of the server | Screenshot: `Plan: 2 to add, 0 to change, 1 to destroy` and `ami ... forces replacement` |
| 11 | Fixed with `lifecycle { ignore_changes = [ami] }` | Plan then showed `1 to add, 0 to change, 0 to destroy` |
| 12 | Approved and applied the one attachment | `Apply complete! Resources: 1 added`; role has both policies |
| 13 | CloudWatch Agent package installed | `amazon-cloudwatch-agent-1.300075.0-1`, status `stopped`, config `not configured` |

**By word only:** the root access key is Inactive; the lab EC2 instances are Stopped; the Fleet Manager node showed Online.

---

## 4. Theory (explained simply)

**Saved plan.** `terraform plan -out=file` stores exactly what Terraform will do. `terraform apply file` then executes exactly that, even if the code changed meanwhile. It is safe change control.

**Terraform state.** A file (`terraform.tfstate`) listing the real resources Terraform manages. Never commit it. Do not delete it before `destroy`.

**Session Manager.** A way to get a terminal inside the server through the AWS console, with **no SSH key and no open inbound port**. The agent on the server connects outward over HTTPS using the server's IAM role, so access is controlled by IAM.

**IMDSv2.** The server's metadata service hands out role credentials. Version 2 requires a session token, which protects against stolen credentials through SSRF. `http_tokens = "required"` turns v1 off. A token-less call returning 401 proves it.

**systemd.** The Linux service manager. It starts services at boot and can restart them. `Restart=always` and `RestartSec=3` mean "restart 3 seconds after any exit".

**What systemd does not do.** It only reacts to a process exit. A hung app that is still alive, a failing health check or a full disk are not handled. GuardRail's external detection and remediation covers those.

**AMI drift.** Our code looks up the *latest* Amazon Linux image every time. When AWS publishes a new image, the `ami` value changes, and an EC2 instance cannot change its image in place, so Terraform wants to **replace** the server. `lifecycle { ignore_changes = [ami] }` stops that. Trade-off: the server will not pick up newer images by itself, and you update on purpose.

**Mutable vs immutable.** Patching a running server in place (mutable) versus replacing it with a new image (immutable). We chose in-place for now.

---

## 5. Practical steps (what was done, in order)

### 5.1 Deploy (10 Dec)
1. Set the profile for this terminal: `$env:AWS_PROFILE = "guardrail-deployer"`.
2. Confirm identity: `aws sts get-caller-identity` (Arn must end with `:user/guardrail-deployer`).
3. Save a plan: `terraform plan "-out=guardrail.tfplan"`.
4. Inspect the saved plan: `terraform show -no-color guardrail.tfplan | Select-String ...`.
5. Apply the saved plan: `terraform apply guardrail.tfplan`.
6. Confirm: `terraform state list`.

### 5.2 Session Manager (11 Dec)
Console (Mumbai) -> Systems Manager -> Fleet Manager -> tick the node -> Node actions -> Connect -> Start terminal session.

### 5.3 Install the app
Create `/opt/guardrail/app.py` (53 lines) on the server and test it locally (see section 6).

### 5.4 Make it a service
Create a no-login user, write the unit file, `daemon-reload`, `enable --now`, then `status` and `curl`.

### 5.5 Failure test
Kill the main process with `kill -9`, watch systemd restart it, read the journal.

### 5.6 CloudWatch policy and the AMI fix
1. Add `aws_iam_role_policy_attachment.cloudwatch_agent` to `iam.tf`.
2. Plan showed a server replacement. **Stopped, did not apply.**
3. Added the `lifecycle` block to `ec2.tf`. Plan became 1 to add.
4. Approval, then apply a saved plan.
5. Installed the agent package on the server.

---

## 6. Commands and full code

### 6.1 PowerShell (your PC, VS Code terminal)
```powershell
cd D:\GuardRail-AWS\terraform
$env:AWS_PROFILE = "guardrail-deployer"
aws sts get-caller-identity
terraform plan "-out=guardrail.tfplan"
terraform show -no-color guardrail.tfplan | Select-String -Pattern "will be created|instance_type|http_tokens|encrypted|volume_size|ingress|Plan:"
terraform apply guardrail.tfplan
terraform state list
```

### 6.2 `application/app.py` (also at `/opt/guardrail/app.py` on the server)
This is the app from Day 3. It serves `/health` (200 and `{"status": "ok"}`), `/` (a short message), and 404 for anything else. It reads `APP_HOST` (default `127.0.0.1`) and `APP_PORT` (default `8080`) from environment variables.

### 6.3 `application/guardrail-app.service` (also at `/etc/systemd/system/guardrail-app.service`)
```ini
[Unit]
Description=GuardRail sample application
After=network.target

[Service]
User=guardrail
Environment=APP_HOST=127.0.0.1
Environment=APP_PORT=8080
ExecStart=/usr/bin/python3 /opt/guardrail/app.py
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

### 6.4 Server commands (Session Manager terminal, Linux Bash)
```bash
whoami
cat /etc/os-release | head -3
curl -s -o /dev/null -w "%{http_code}\n" http://169.254.169.254/latest/meta-data/   # 401 = IMDSv2 enforced

wc -l /opt/guardrail/app.py
python3 -c "import ast; ast.parse(open('/opt/guardrail/app.py').read()); print('SYNTAX_OK')"

sudo systemctl daemon-reload
sudo systemctl enable --now guardrail-app
sudo systemctl status guardrail-app --no-pager
curl -s http://127.0.0.1:8080/health
```

### 6.5 The failure test (kill -9)
```bash
OLD=$(systemctl show guardrail-app -p MainPID --value)
echo "Old PID: $OLD"
date -u +%T
sudo kill -9 $OLD
sleep 1
systemctl is-active guardrail-app      # activating
sleep 5
systemctl is-active guardrail-app      # active
NEW=$(systemctl show guardrail-app -p MainPID --value)
echo "New PID: $NEW"
curl -s http://127.0.0.1:8080/health
sudo journalctl -u guardrail-app -n 8 --no-pager
```

### 6.6 Terraform code added
`iam.tf`:
```hcl
resource "aws_iam_role_policy_attachment" "cloudwatch_agent" {
  role       = aws_iam_role.ec2.name
  policy_arn = "arn:aws:iam::aws:policy/CloudWatchAgentServerPolicy"
}
```
`ec2.tf`, inside `resource "aws_instance" "app"`, before its closing brace:
```hcl
  lifecycle {
    ignore_changes = [ami]
  }
```

### 6.7 Agent install
```bash
sudo dnf install -y amazon-cloudwatch-agent
rpm -q amazon-cloudwatch-agent
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
```

---

## 7. Explanation of the important commands

| Command | Meaning |
|---|---|
| `terraform plan "-out=guardrail.tfplan"` | Save the plan. The quotes stop PowerShell splitting the argument at the dot |
| `terraform apply guardrail.tfplan` | Execute exactly the saved plan. No yes/no prompt |
| `terraform state list` | List what Terraform manages |
| `systemctl enable --now` | Start now and at every boot |
| `kill -9` | SIGKILL: cannot be caught, simulates a crash |
| `systemctl show ... -p MainPID --value` | Print only the main process ID |
| `journalctl -u guardrail-app -n 8` | Last 8 log lines of the service |
| `ast.parse(...)` | Checks Python grammar and writes nothing (unlike `py_compile`) |
| `lifecycle { ignore_changes = [ami] }` | Do not react when the AMI value changes |

---

## 8. Expected and observed outputs

| Check | Expected | Observed |
|---|---|---|
| Saved plan | `Plan: 11 to add, 0 to change, 0 to destroy` | Matched |
| `whoami` in Session Manager | `ssm-user` | `ssm-user` |
| Token-less metadata call | `401` | `401` |
| App file | about 53 lines, `SYNTAX_OK` | 53 lines, `SYNTAX_OK` |
| `/health` | `{"status": "ok"}` | Matched. `/nothing` gave 404 |
| Service | `active (running)`, `enabled` | Matched, PID 59601 |
| Kill test | new PID, back in seconds | New PID 59766, about 4 seconds |
| Plan after adding the attachment | `1 to add` | First `2 to add, 1 to destroy` (AMI replacement), then `1 to add` after the fix |
| Agent after install | `stopped`, `not configured` | Matched |

**Kill test timeline (UTC, from the journal):** killed about 12:22:00, restart scheduled 12:22:03, started 12:22:04.

---

## 9. Errors met and how they were fixed

| Error or surprise | Cause | Fix |
|---|---|---|
| `Error: Too many command line arguments` | PowerShell splits `-out=guardrail.tfplan` at the dot | Quote it: `"-out=guardrail.tfplan"` |
| `PermissionError ... /opt/guardrail/__pycache__` | `py_compile` tried to write into a root-owned folder as `ssm-user` | Not a code error. Used `ast.parse` instead (writes nothing) |
| Terminal looked jumbled after a long paste | Screen redraw only | The file was intact (53 lines, `SYNTAX_OK`) |
| `+ ingress = (known after apply)` looked like a rule | It is a computed attribute, not an inbound rule | None needed. No `ingress` rule exists |
| `2 to add, 1 to destroy` | `ami` changed because a newer Amazon Linux image was published | `lifecycle { ignore_changes = [ami] }`, then plan again |
| `git log` stuck on `(END)` | Git opened a pager | Press `q` |
| Server notice about a newer Amazon Linux release | Informational | Ignore. Do not run the upgrade command |

---

## 10. Architecture after Day 4

```
Your PC (Terraform, AWS CLI profile guardrail-deployer)
        |
        v
AWS Mumbai (ap-south-1)
  VPC 10.0.0.0/16
    Public subnet 10.0.1.0/24 -> route table -> Internet Gateway
      EC2 t3.micro (Amazon Linux 2023, IMDSv2 required, encrypted 8 GB disk)
        - Security group: NO inbound rules, egress 443 only
        - IAM role: SSM core + CloudWatch Agent policy
        - systemd service guardrail-app (/opt/guardrail/app.py, port 8080 on localhost)
Access: Console -> Systems Manager -> Session Manager (no SSH)
```

---

## 11. Real-world use

- Saved plans are how teams control change in production pipelines (review, then apply exactly that).
- Session Manager removes SSH keys and open ports, which is why security teams prefer it.
- Enforcing IMDSv2 is a standard hardening item in cloud security reviews.
- Service supervisors (systemd, Kubernetes restarts) handle process crashes. Operations teams add external monitoring for the failures supervisors can't see.
- Detecting AMI drift in a plan is a typical "plan caught a risky change" story.

---

## 12. Interview questions and answers

1. **Why apply a saved plan?** It executes exactly what was reviewed, even if code or AWS changed meanwhile.
2. **What is Terraform state, and why not commit it?** A record of real resources used to plan changes. It can contain sensitive values and describes live infrastructure, so it belongs in a protected remote backend.
3. **How can you manage EC2 without opening SSH?** Systems Manager Session Manager. The agent connects outward over HTTPS using the instance role, and access is controlled and logged through IAM.
4. **What does IMDSv2 protect against?** Stolen role credentials through SSRF, because it needs a session token.
5. **Why did Terraform want to replace the instance?** The `ami` argument changed because the data source returned a newer image, and `ami` cannot change in place.
6. **What does `ignore_changes` do, and what is the risk?** It stops Terraform reacting to listed attributes. The risk is hiding real drift, so use it narrowly.
7. **What does `Restart=always` cover, and what doesn't it?** Process exits and crashes. Not hangs, failed health checks or full disks.
8. **What is the difference between `enable` and `start`?** `start` runs now, `enable` runs at boot. `enable --now` does both.
9. **Why run a service as a non-root user?** If it is compromised, the attacker gets only that user's limited rights.
10. **Honest labelling question: who recovered the app in the kill test?** systemd did, not GuardRail. GuardRail's own recovery is measured later.

---

## 13. Quick revision

- Quote the plan flag in PowerShell: `"-out=guardrail.tfplan"`.
- Plan first, read it, only then apply the saved plan.
- 401 on a token-less metadata call = IMDSv2 enforced.
- `ssm-user` appears in Session Manager. Session IDs starting with `root-` mean you signed in to the console as root.
- A crashed service restarted in about 4 seconds by systemd (`RestartSec=3`).
- AMI change forces replacement. Fix: `ignore_changes = [ami]`.
- Never commit `.tfstate` or `.tfplan`.

---

## 14. Repetition checklist (redo from memory)

- [ ] Set `$env:AWS_PROFILE` and verify the identity is not root
- [ ] Save a plan, check counts, apply the saved plan
- [ ] List the state
- [ ] Open a Session Manager terminal
- [ ] Prove IMDSv2 with the 401 test
- [ ] Put the app on the server and test `/health` and a 404
- [ ] Write the unit file and start the service
- [ ] Kill the process and read the journal
- [ ] Read a plan for "must be replaced" before every apply
- [ ] Explain why `ignore_changes = [ami]` was added

---

## 15. Pending items at the end of Day 4

- Configure and start the CloudWatch Agent (done on Day 5)
- Root access key still only **Inactive**, not deleted (delete later, with approval)
- Lab EC2 instances (stopped, by word only) still cost a little for their disks. The decision about them belongs to the learner
- AWS Budget skipped by choice
- The app, service and agent were installed by hand. A `destroy` would delete them, so a later task should automate this (user data or Systems Manager)

---

## 16. Next plan

1. Write the CloudWatch Agent configuration, start it, and see the metrics in CloudWatch.
2. Create the first alarm and measure detection time with a controlled failure.
3. Then EventBridge and Lambda for automated response.
