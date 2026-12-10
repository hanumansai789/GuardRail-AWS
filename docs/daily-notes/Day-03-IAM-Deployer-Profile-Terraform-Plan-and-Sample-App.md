# Day 3: Limited IAM Identity, Root Key Deactivation, Terraform Plan, Cost Estimate and Sample App

**Dates:** Sunday 6 December 2026 and Monday 7 December 2026 (two work sessions covered in one note)
**Project:** GuardRail AWS
**Save this file as:** `D:\GuardRail-AWS\docs\daily-notes\Day-03-IAM-Deployer-Profile-Terraform-Plan-and-Sample-App.md`

> Accuracy rule used in these notes: only things you confirmed (by output, screenshot or your own words) are marked as done. Where you confirmed in words but I did not see the output, it says so. **Nothing for GuardRail has been deployed to AWS yet.** No keys, passwords, user IDs or account IDs are included.

---

## 1. Title and Date

Day 3 (6 and 7 Dec 2026): replaced root credentials with a least-privilege deployer identity, proved its permissions with an allowed and a denied call, deactivated the root access key, ran `terraform plan` (11 resources), prepared a cost estimate, and built a sample application with a health endpoint.

## 2. Today's Learning Objectives

1. Confirm the IAM user `guardrail-deployer` and its policy.
2. Create an access key and store it safely in a named AWS CLI profile.
3. Test that the new identity works and that it is blocked outside Mumbai.
4. Deactivate (not delete) the root access key.
5. Run `terraform plan` and read the result.
6. Estimate the cost of a short deployment before asking for approval.
7. Build a small sample application with a `/health` endpoint.

## 3. Work Completed (confirmed by you)

| # | Task | Evidence | Status |
|---|---|---|---|
| 1 | IAM user `guardrail-deployer` exists (created 29 Nov, about 20:59 IST) | Console screenshot | Done |
| 2 | Policy `guardrail-deployer-policy` attached directly (Customer managed), no permissions boundary | Permissions tab screenshot | Done |
| 3 | Console password not enabled, MFA devices 0, access keys 0 (at the time of the 6 Dec screenshot) | Security credentials screenshot | Done |
| 4 | Access key created and CLI profile `guardrail-deployer` configured with Region `ap-south-1` | `aws sts get-caller-identity --profile guardrail-deployer` and `aws configure list --profile guardrail-deployer` output | Done |
| 5 | Permission test, allowed: `describe-vpcs` in `ap-south-1` | Terminal screenshot (listed the default VPC) | Done |
| 6 | Permission test, denied: `describe-vpcs` in `us-east-1` | Terminal screenshot (`UnauthorizedOperation`) | Done |
| 7 | Root access key deactivated | Your words ("Root key is inactive"); I did not see the console status or the follow-up terminal checks | Confirmed in words only |
| 8 | `terraform plan` succeeded: `Plan: 11 to add, 0 to change, 0 to destroy.` | Terminal screenshot | Done |
| 9 | Free plan status rechecked | Screenshot: $144.23 credits, 28 days remaining | Done |
| 10 | Cost estimate prepared from current price pages | Web search done in the session | Done (estimate only) |
| 11 | `application/app.py` created and started; `Invoke-RestMethod http://127.0.0.1:8080/` returned "GuardRail sample app is running" | Terminal screenshot | Done |
| 12 | Day 1 and Day 2 detailed notes generated | Files delivered to you | Done (push not confirmed) |

**Observed facts worth remembering**
- The IAM user's policy list showed exactly one policy, type "Customer managed", attached "Directly", permissions boundary "not set".
- Mumbai `describe-vpcs` returned only the **default VPC** (`IsDefault: true`, CIDR `172.31.0.0/16`). `guardrail-vpc` does not exist because nothing is deployed.
- The Virginia call failed with: "You are not authorized to perform: ec2:DescribeVpcs because no identity-based policy allows the ec2:DescribeVpcs action". That wording means an **implicit deny**.
- `terraform plan` showed resources in `ap-south-1`, tags `Project = guardrail` and `Name = guardrail-vpc`, and an egress rule for TCP 443 to `0.0.0.0/0`. It ended with the note "You didn't use the -out option to save this plan".
- Credits: $147.36 (16 Nov), $145.17 (29 Nov), $144.23 (7 Dec). That is about $0.94 used in the 8 days to 7 Dec with no GuardRail resources running. My guess (not verified): the disks of your stopped lab instances.
- The `Invoke-WebRequest` command showed a "Script Execution Risk" security prompt. The fix is the `-UseBasicParsing` switch.

**Not confirmed yet:** the root key's Inactive status and the follow-up terminal tests, the pre-flight filtered plan output, `*.tfplan` added to `.gitignore`, the sample app's `/health` 200 and `/nothing` 404 checks, the sample app commit, and the push of the Day 1 and Day 2 notes.

## 4. Detailed Theory

### 4.1 Named AWS CLI profiles
- **What:** a named set of credentials and settings, for example `guardrail-deployer`, stored in `C:\Users\<you>\.aws\credentials` and `config`.
- **Why:** it lets several identities coexist, so you never mix them up and you can switch safely.
- **How:** `aws configure --profile <name>` saves it. `--profile <name>` on a command, or `$env:AWS_PROFILE = "<name>"` for a terminal window, selects it.
- **In GuardRail:** Terraform and the CLI use the `guardrail-deployer` profile. The AWS Terraform provider reads the same profile.
- **Where it is stored:** outside the project folder, so Git never sees it. `.gitignore` also blocks `.aws/` as a second layer.
- **Telugu:** Profile అంటే ప్రతి వ్యక్తికి ప్రత్యేక తాళం చెవి. ఏ తాళం చెవి వాడుతున్నామో స్పష్టంగా తెలుస్తుంది, కాబట్టి తప్పు తాళం వాడే ప్రమాదం ఉండదు.

### 4.2 IAM user without console access
A programmatic-only user has no password to phish and no website login. Its power is limited by its attached policy. Our policy allows EC2 only in Mumbai, IAM only for `guardrail-*` names, attaches only approved policies, and passes roles only to EC2.

### 4.3 Allowed, implicit deny, explicit deny
| Term | Meaning |
|---|---|
| Allow | A statement grants the action |
| Implicit deny | No statement allows the action, so it is refused (what you saw in Virginia) |
| Explicit deny | A `Deny` statement refuses the action and always wins over Allow |

A trustworthy permission setup is tested on both sides: something it must allow and something it must block.

### 4.4 Safe credential rotation order
1. Create the new identity.
2. Switch the tools to it and test.
3. **Deactivate** the old key (reversible).
4. Wait a few days to find hidden dependencies.
5. **Delete** the old key.

Deactivating first is safer than deleting first. Root access keys are especially risky because MFA does not protect API keys and IAM policies cannot restrict root.

### 4.5 `terraform plan`
- **What:** reads your `.tf` files, queries AWS (read-only), and prints what `apply` would do.
- **Symbols:** `+` create, `~` change, `-` destroy. `(known after apply)` means AWS assigns the value at creation (for example IDs).
- **`-out`:** `terraform plan -out=guardrail.tfplan` saves the plan so `terraform apply guardrail.tfplan` executes exactly what you reviewed.
- **Why 11 resources:** VPC, Internet Gateway, subnet, route table, association, security group, egress rule, IAM role, policy attachment, instance profile, EC2 instance. Data blocks only read.
- **State:** `apply` will create `terraform.tfstate`, which records what exists. Keep it out of Git (`.gitignore` already blocks it) and do not delete it before `destroy`.

### 4.6 Cost components of one EC2 (estimate)
| Item | Rate found | Note |
|---|---|---|
| t3.micro compute, Mumbai | about $0.0112 per hour | From third-party price trackers. Not taken from AWS's own page, so verify |
| Public IPv4 address | $0.005 per IP per hour | From AWS's announcement. A free allowance of 750 hours per month was announced for the older 12-month Free Tier, and I could not confirm it applies to your free plan |
| gp3 disk | $0.08 per GB-month in AWS's examples | The Mumbai rate was not verified. 8 GB is small |

Rough total: about **$0.42 per day** (about $0.02 per hour). A stopped instance still pays for its disk until terminated. No NAT Gateway is used, which avoids the expensive component. Verify numbers with the AWS Pricing Calculator before relying on them.

### 4.7 Health endpoint and HTTP status codes
A health endpoint is a URL (here `/health`) that answers "are you working?". Status code 200 means healthy, 5xx means unhealthy, 404 means not found. Automation can act on the code alone. The app binds to `127.0.0.1` (localhost only), which reduces attack surface. Settings come from environment variables (`APP_HOST`, `APP_PORT`) with safe defaults.

### 4.8 PowerShell web commands
| Command | Use |
|---|---|
| `Invoke-RestMethod <url>` | Fetch and parse JSON into an object |
| `Invoke-WebRequest <url> -UseBasicParsing` | Get the raw response (status code, headers) without the old parsing prompt |

## 5. Practical Implementation, Step by Step

### Step 5.1: Verify the IAM user (AWS Console, read-only)
- **Where:** AWS Console, IAM, Users, `guardrail-deployer`.
- **Observed:** Permissions tab showed one customer-managed policy, attached directly. Security credentials tab showed console password "Not enabled", MFA (0), Access keys (0).

### Step 5.2: Create the access key and the CLI profile
- **Where:** AWS Console (Security credentials tab, Create access key, use case Command Line Interface), then the VS Code terminal in `D:\GuardRail-AWS`.
- **Rules followed:** no CSV download, no screenshot of the secret, key stored only in the CLI profile.

```powershell
aws configure --profile guardrail-deployer
```
Prompts: Access Key ID, Secret Access Key (pasted from the console), Default region `ap-south-1`, output format `json`.

### Step 5.3: Verify the profile (VS Code terminal)

```powershell
aws sts get-caller-identity --profile guardrail-deployer
aws configure list --profile guardrail-deployer
```
- **Observed:** the `Arn` ended with `:user/guardrail-deployer` (not `:root`), profile `guardrail-deployer`, region `ap-south-1`, keys masked, stored in the shared credentials file.

### Step 5.4: Permission tests (VS Code terminal)

```powershell
aws ec2 describe-vpcs --region ap-south-1 --profile guardrail-deployer
aws ec2 describe-vpcs --region us-east-1 --profile guardrail-deployer
```
- **Observed:** Mumbai listed the default VPC (allowed). Virginia returned `UnauthorizedOperation` (blocked). This proves the Region condition works.

### Step 5.5: Deactivate the root access key
- **Where:** AWS Console, account name, Security credentials, Access keys, select the key, Actions, Deactivate.
- **Status:** you told me the root key is inactive. The planned follow-up checks were:

```powershell
aws sts get-caller-identity
```
Expected: an error (the default profile still uses the root key, which is now inactive). Then:

```powershell
$env:AWS_PROFILE = "guardrail-deployer"
aws sts get-caller-identity
```
Expected: the Arn ends with `:user/guardrail-deployer`. The environment variable lasts for that terminal window only. The root key stays deactivated, not deleted, so it can be reactivated if something breaks.

### Step 5.6: `terraform plan` (VS Code terminal)

```powershell
cd D:\GuardRail-AWS\terraform
$env:AWS_PROFILE = "guardrail-deployer"
terraform plan
```
- **Observed:** `Plan: 11 to add, 0 to change, 0 to destroy.` The plan call succeeded, which also shows that the AMI lookup permission works. Because the root key is inactive, a successful plan indicates the deployer profile was the one in use (this is my inference, since the profile variable output was not shown).
- `plan` creates nothing.

### Step 5.7: Cost estimate and approval request
A cost table (section 4.6) and a deployment approval request were prepared. You have **not** given approval to deploy. No `apply` has been run.

### Step 5.8: Sample application
- **Where:** VS Code editor (`application\app.py`), then two VS Code terminals.
- **Run (terminal 1):**

```powershell
cd D:\GuardRail-AWS
python application\app.py
```
Expected: `INFO Starting app on 127.0.0.1:8080`. The terminal stays busy while the server runs.

- **Test (terminal 2):**

```powershell
Invoke-RestMethod http://127.0.0.1:8080/health
Invoke-RestMethod http://127.0.0.1:8080/
(Invoke-WebRequest http://127.0.0.1:8080/health -UseBasicParsing).StatusCode
try { Invoke-WebRequest http://127.0.0.1:8080/nothing -UseBasicParsing } catch { $_.Exception.Response.StatusCode.value__ }
```
Expected: `status ok`, then the message, then `200`, then `404`.

- **Observed:** `/` returned "GuardRail sample app is running". The first attempt at the status-code check showed a Security Warning prompt (answer N, then rerun with `-UseBasicParsing`). The `/health`, 200 and 404 results were not shown to me.
- **Stop the app:** Ctrl + C in terminal 1. Expected: `INFO Stopping app`.
- **Save to Git:**

```powershell
cd D:\GuardRail-AWS
git add application/app.py
git commit -m "Add sample app with health endpoint"
git push
```
(The commit was not confirmed yet.)

## 6. Commands and Complete Code

### 6.1 `application/app.py` (full code)

```python
"""GuardRail sample application: a tiny web server with a health endpoint."""
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

# Settings come from environment variables, with safe defaults.
HOST = os.environ.get("APP_HOST", "127.0.0.1")  # localhost only
PORT = int(os.environ.get("APP_PORT", "8080"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


class Handler(BaseHTTPRequestHandler):
    """Handles incoming HTTP GET requests."""

    def _send_json(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {"status": "ok"})
        elif self.path == "/":
            self._send_json(200, {"message": "GuardRail sample app is running"})
        else:
            self._send_json(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        # Send the web server's access log through our logger
        logging.info("%s - %s", self.address_string(), fmt % args)


def main():
    server = HTTPServer((HOST, PORT), Handler)
    logging.info("Starting app on %s:%s", HOST, PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Stopping app")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
```

### 6.2 Terraform and policy files
Unchanged from Day 2 (`versions.tf`, `variables.tf`, `network.tf`, `security.tf`, `iam.tf`, `ec2.tf`, `docs/iam/guardrail-deployer-policy.json`). See the Day 2 notes for the complete code.

### 6.3 Commands used today
| Command | Where | Meaning |
|---|---|---|
| `aws configure --profile guardrail-deployer` | VS Code terminal | Save credentials into a named profile |
| `aws sts get-caller-identity --profile ...` | VS Code terminal | Show which identity is used |
| `aws configure list --profile ...` | VS Code terminal | Show masked settings and where they come from |
| `aws ec2 describe-vpcs --region <r> --profile ...` | VS Code terminal | Read-only permission test |
| `$env:AWS_PROFILE = "guardrail-deployer"` | VS Code terminal (PowerShell) | Select a profile for this window |
| `terraform plan` | VS Code terminal in `terraform` folder | Preview changes |
| `python application\app.py` | VS Code terminal | Run the sample app |
| `Invoke-RestMethod` / `Invoke-WebRequest -UseBasicParsing` | VS Code terminal | Call the app |

## 7. Explanation of Commands and Code

### `app.py`
- `os.environ.get("APP_HOST", "127.0.0.1")`: reads a setting, with a safe default. No secrets are in code.
- `BaseHTTPRequestHandler`: Python's built-in handler for web requests, so nothing needs installing.
- `do_GET`: runs for each GET request. `/health` returns 200 with `{"status": "ok"}`, `/` returns a message, anything else returns 404.
- `_send_json`: builds the status line, headers (`Content-Type`, `Content-Length`) and a JSON body.
- `log_message`: routes the server's access log through Python logging.
- `serve_forever()`: keeps the server running until Ctrl + C.

### Profile commands
- `--profile guardrail-deployer`: use that identity instead of the default (root) one.
- `aws configure list` shows only the last four characters of keys. Crop that part out of photos in future.

### `terraform plan`
- Output lines starting with `+` are resources to create. `(known after apply)` marks values AWS decides. The summary line is the quickest check.

## 8. Expected Outputs and Verification

| Check | Success looks like |
|---|---|
| `aws sts get-caller-identity --profile guardrail-deployer` | Arn ends with `:user/guardrail-deployer`, not `:root` |
| Mumbai `describe-vpcs` | JSON with the default VPC |
| Virginia `describe-vpcs` | `UnauthorizedOperation` (this error is the success) |
| `terraform plan` | `Plan: 11 to add, 0 to change, 0 to destroy.` |
| App start | `INFO Starting app on 127.0.0.1:8080` |
| `/health` status code | `200` |
| Unknown path | `404` |

## 9. Errors and Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `UnauthorizedOperation` in Virginia | No policy allows EC2 outside Mumbai | Expected. It proves least privilege works |
| Arn ends with `:root` | Command run without `--profile` (default profile is root) | Add `--profile guardrail-deployer` or set `$env:AWS_PROFILE` |
| Default profile commands fail after deactivation | The root key is inactive | Expected. Use the deployer profile |
| `$env:AWS_PROFILE` forgotten in a new terminal | The setting lives only for that window | Set it again |
| `InvalidClientTokenId` or `SignatureDoesNotMatch` | Key copied wrongly | Run `aws configure --profile guardrail-deployer` again |
| Key page closed before copying the secret | The secret is shown once | Delete that key and create a new one |
| `Invoke-WebRequest` "Script Execution Risk" prompt | Old HTML parsing behavior in Windows PowerShell | Answer N, rerun with `-UseBasicParsing` |
| `Address already in use` | Port 8080 busy | `$env:APP_PORT="8081"` and use 8081 in URLs |
| Terraform `AccessDenied` during a future apply | Policy lacks one action | Read the message, add only that permission (your "IAM permission failure" scenario) |

## 10. Architecture and Workflow

### Credential flow (now in place)

```
Root access key (inactive, not yet deleted)
        X  (no longer used)

IAM user guardrail-deployer + guardrail-deployer-policy
        |
   named CLI profile  ->  AWS CLI and Terraform (ap-south-1)
```

### Deployment flow (planned, not executed)

```
terraform plan -out=guardrail.tfplan   (review: 11 resources)
        |
   your explicit approval
        |
terraform apply guardrail.tfplan       (creates 11 resources, billable EC2)
        |
verify in Systems Manager, then terraform destroy after the test (with approval)
```

### Sample app (local, planned on EC2 later)

```
Client --GET /health--> app.py (127.0.0.1:8080) --> 200 {"status":"ok"}
Monitoring (later): CloudWatch alarm on health failures -> EventBridge -> Lambda -> SSM runbook
```

## 11. Real-World Applications

- Teams give automation a scoped identity (and later short-lived credentials such as GitHub OIDC), never root keys.
- A health endpoint is how load balancers, monitors and recovery automation decide whether a service is alive.
- Reviewing `terraform plan` before every apply is a standard change-control practice.
- Testing both an allowed and a denied call is how engineers verify least privilege.

## 12. Interview Questions and Answers

**Basic**
1. *What is an IAM user without console access?* An identity for programmatic use only, so it has no password to phish.
2. *What does `aws sts get-caller-identity` tell you?* Which identity your requests use.
3. *What does `terraform plan` do?* Shows planned changes without applying them.
4. *What is a health check endpoint?* A URL that reports whether a service works.

**Intermediate**
5. *Why use named AWS CLI profiles?* They separate identities and prevent using the wrong one.
6. *Why deactivate an access key before deleting it?* It is reversible, so hidden dependencies can be found safely.
7. *Why bind a server to `127.0.0.1`?* Only local processes can reach it, which shrinks the attack surface.
8. *Why save a plan with `-out`?* So that apply runs exactly the reviewed plan.
9. *Implicit versus explicit deny?* Implicit means no statement allowed it, explicit means a `Deny` statement refused it and always wins.

**Advanced**
10. *Why are root access keys dangerous even with MFA?* MFA protects console login, not API keys, and root cannot be restricted by IAM policies.
11. *How did you prevent privilege escalation in the deployer policy?* The policy limits which managed policies can be attached to roles, restricts role names to `guardrail-*`, and limits `iam:PassRole` to EC2.
12. *What stays in Terraform state, and why keep it out of Git?* The record of real resources, which can contain sensitive values.

**Scenario questions**
- *Terraform apply fails with AccessDenied. What do you do?* Read which action and resource are denied, add exactly that permission with a narrow scope, and rerun.
- *Your credits drop although nothing seems to run. What do you check?* Bills by service and Region, leftover instances and disks in all Regions (for example EC2 Global View), and unattached volumes or IPs.

**Common interview mistakes:** claiming a policy is least-privilege without testing a denied action, leaving long-lived keys active, and deleting a credential before confirming its replacement works.

**How to explain it:** "I replaced root credentials with a limited IAM user and a named CLI profile, verified it with one allowed and one denied call, deactivated the root key, and reviewed an 11-resource Terraform plan before any deployment."

(No performance numbers yet. Do not claim any until real tests are measured.)

## 13. Quick Revision Notes

- Always check `aws sts get-caller-identity`: `:root` is bad, `:user/guardrail-deployer` is what we want.
- Named profile, set per window with `$env:AWS_PROFILE`.
- Test allowed and denied calls. `UnauthorizedOperation` outside Mumbai is the success.
- Rotation order: create, test, deactivate, wait, delete.
- `plan` previews, `apply` creates, `destroy` deletes. Only `apply` and `destroy` change AWS.
- Stopped instance: the disk still costs. Terminated: free.
- Estimated cost of one test EC2: about $0.42 per day (estimate, verify).
- Health endpoint: 200 healthy, 404 not found. Use `-UseBasicParsing` with `Invoke-WebRequest`.
- Keys and account IDs never go into Git or chat.

## 14. Practical Repetition Checklist

- [ ] Configure a named profile from scratch and prove it with `get-caller-identity`.
- [ ] Explain why the Virginia call failed and why that is good.
- [ ] Deactivate and reactivate an access key (only for a test key) and explain why deactivation comes first.
- [ ] Run `terraform plan` and explain the `Plan:` line and the `+` symbols.
- [ ] Explain the cost parts of one EC2 (compute, public IPv4, disk).
- [ ] Write `app.py` from memory, run it and test `/health`, `/` and a 404 path.
- [ ] Explain why the app listens on `127.0.0.1`.

## 15. Pending Tasks

1. Confirm the root key shows **Inactive** (console screenshot) and that `aws sts get-caller-identity` without a profile now fails.
2. Run the pre-flight filtered plan command and send the output (instance type, `http_tokens`, `encrypted`, volume size, no `ingress`).
3. Add `*.tfplan` to `.gitignore`.
4. Finish the sample app checks (`/health` 200 and `/nothing` 404) and commit `app.py`.
5. Push the Day 1, Day 2 and Day 3 notes to GitHub.
6. Decide on deployment (**no approval has been given**). Before any `apply`: review the plan with `-out`, read the cost and security impact again, then give an explicit approval.
7. After a day or two with everything working, delete the root access key (needs your approval).
8. Decide what to do with the stopped lab instances and their disks (your lab, your decision).
9. AWS Budget: skipped by your choice. Reconsider before long-running tests.
10. Make the `AWS_PROFILE` setting convenient (optional).

## 16. Next Learning Plan

1. Pre-flight check, then the deployment decision (approve or wait).
2. If approved: `terraform plan -out=guardrail.tfplan`, `terraform apply guardrail.tfplan`, check that the instance appears in Systems Manager, and connect with Session Manager.
3. Run the sample app on the EC2 as a `systemd` service (Linux services lesson).
4. Install and configure the CloudWatch Agent, then logs, metrics and the first alarm.
5. Destroy the test environment after the session (with your approval), and update the cost notes with real numbers.

Schedule note: on 7 Dec the free plan showed 28 days remaining (to 3 Jan 2027) and $144.23 in credits. The project is roughly 20 to 22 percent complete, so deployment-heavy work should be done in short deploy, test and destroy sessions.
