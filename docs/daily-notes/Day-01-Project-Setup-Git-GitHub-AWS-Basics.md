# Day 1: Project Setup, Git, GitHub and AWS Fundamentals

**Date:** Monday, 16 November 2026
**Project:** GuardRail AWS: An Event-Driven Self-Healing and Automated Incident Response Platform for EC2 Workloads
**Save this file as:** `D:\GuardRail-AWS\docs\daily-notes\Day-01-Project-Setup-Git-GitHub-AWS-Basics.md`

> Accuracy rule used in these notes: only things you confirmed (by output, screenshot or your own words) are marked as done. Theory we only discussed is marked **THEORY ONLY**. No passwords, keys or account IDs are included.

---

## 1. Title and Date

Day 1 of GuardRail AWS: preparing the laptop, the project folder, Git and GitHub, and learning the first AWS ideas (Region, Availability Zone, IAM, Budgets).

## 2. Today's Learning Objectives

1. Check that all development tools are installed.
2. Prepare the project folder structure.
3. Initialize Git, set identity, make the first commit.
4. Create a private GitHub repository and push the code.
5. Understand AWS Regions and Availability Zones (theory).
6. Understand IAM basics and AWS Budgets (theory).
7. Check the AWS free plan status (credits and days remaining).

## 3. Work Completed (confirmed by you)

| # | Task | Evidence you showed | Status |
|---|---|---|---|
| 1 | Verified tool versions | Terminal output | Done |
| 2 | Project folder structure at `D:\GuardRail-AWS` | `Get-ChildItem` listing | Done |
| 3 | `git init` | "Initialized empty Git repository" | Done |
| 4 | Git identity (name and email) configured | `git config --global --list` | Done |
| 5 | `.gitkeep` placeholders, `.gitignore`, README content | Folder listing and later GitHub view | Done |
| 6 | Branch renamed to `main`, first commit `229da12` | `git log --oneline` | Done |
| 7 | Private GitHub repo created and pushed | `git remote -v`, `origin/main` in log | Done |
| 8 | Day 1 notes committed (`69f9c73`) | `git log --oneline` | Done |
| 9 | AWS free plan status checked | Screenshot | Done |

**Observed tool versions:**

| Tool | Version |
|---|---|
| Git | 2.55.0.windows.3 |
| Python | 3.14.3 |
| AWS CLI | 2.36.11 |
| VS Code | 1.144.0 |
| Terraform | v1.17.1 (a newer v1.17.2 was available, not required) |

**Observed AWS free plan status (16 Nov):** $147.36 credits remaining, 49 days remaining, free access ends 3 Jan 2027 or when credits are used up.

**Not done on Day 1:** no AWS resource was created, AWS Budget was not created, MFA was handled separately by you (you later said you had already set it up).

## 4. Detailed Theory

### 4.1 Git and GitHub

- **What:** Git is a version-control tool that saves snapshots (commits) of your project on your own computer. GitHub is a website that stores a copy of your Git repository online.
- **Why:** If you break something, you can go back to an older snapshot. GitHub gives a backup and a public portfolio.
- **How:** Three stages: `git add` (choose files), `git commit` (save a snapshot locally), `git push` (upload to GitHub).
- **Where used in companies:** Every DevOps team keeps application code and infrastructure code in Git.
- **In GuardRail:** All Terraform, Python, runbooks and documentation live in this repo, and GitHub Actions will later read it to validate and deploy.
- **Telugu:** Commit అంటే game లో "save point" లాంటిది. తప్పు జరిగితే ఆ save point కి తిరిగి వెళ్లవచ్చు.

### 4.2 `.gitignore`

- **What:** A file listing things Git must never upload.
- **Why:** Terraform creates state files (`*.tfstate`) that can contain secrets. Keys and `.env` files must never reach GitHub.
- **In GuardRail:** Protects state files, keys, Python caches and zip packages.

### 4.3 `.gitkeep`

Git does not track empty folders. A tiny placeholder file called `.gitkeep` makes the empty folder appear on GitHub.

### 4.4 AWS Region and Availability Zone (THEORY ONLY)

- **Region:** a geographic area with AWS data centers, for example Mumbai `ap-south-1`.
- **Availability Zone (AZ):** separate data-center groups inside a Region, for example `ap-south-1a`.
- **Why it matters:** resources are created per Region. If you build in Mumbai and look in Virginia, resources seem missing.
- **In GuardRail:** planned Region is Mumbai (`ap-south-1`).
- **Telugu:** Region అంటే ఒక ప్రాంతంలోని AWS data center ప్రాంతం. AZ అంటే ఆ Region లోని వేర్వేరు భవనాల గుంపులు.

### 4.5 IAM basics (THEORY ONLY)

| Term | Analogy | Meaning |
|---|---|---|
| Root account | Building owner with master key | Full power, protect with MFA, avoid daily use |
| IAM user | Employee with own key card | Long-term identity for a person |
| IAM role | Temporary visitor badge | Temporary permissions assumed by a service or person |
| IAM policy | Rules on the card | JSON document listing allowed actions |
| Least privilege | Only the keys you need | Grant the minimum permissions |

Roles give temporary credentials automatically, so nothing needs to be stored or leaked.

### 4.6 AWS Budgets (THEORY ONLY)

A budget sends an alert when real or forecast spending crosses a limit. It **does not stop** resources, and billing data can lag by hours. (You later chose to skip creating a budget for now.)

### 4.7 Infrastructure as Code (THEORY ONLY on Day 1)

Describing infrastructure in code (Terraform) instead of clicking in the console. Benefits: repeatable, version-controlled, reviewable, easy to destroy.

## 5. Practical Implementation, Step by Step

### Step 5.1: Verify the tools

- **Where:** Windows PowerShell.
- **How to open:** Start menu, type PowerShell, press Enter.
- **Commands:**

```powershell
terraform -version
python --version
aws --version
code --version
git --version
```

- **Expected / observed:** versions listed in section 3. Terraform printed an "out of date" note, which is harmless.

### Step 5.2: Check the project folder

- **Where:** Windows PowerShell.

```powershell
cd D:\GuardRail-AWS
Get-ChildItem
```

- **Observed:** folders `application`, `docs`, `lambda`, `monitoring`, `runbooks`, `terraform`, `tests`, and an empty `README.md` (0 bytes).
- **Explanation:** `cd` changes folder. `Get-ChildItem` lists files (like `dir`).

### Step 5.3: Initialize Git and set identity

```powershell
git init
git config --global user.name "<your GitHub username>"
git config --global user.email "<your email>"
git config --global --list
```

- **Observed:** "Initialized empty Git repository in D:/GuardRail-AWS/.git/", and the list showed your name and email.
- **Explanation:** `git init` creates the hidden `.git` folder. `--global` stores identity for all repos on this PC.

### Step 5.4: Create placeholders, `.gitignore` and README, then first commit

- **Placeholders** (PowerShell, in `D:\GuardRail-AWS`):

```powershell
New-Item -ItemType Directory -Path .github\workflows -Force | Out-Null
foreach ($d in "application","lambda","monitoring","runbooks","terraform","tests","docs\architecture","docs\daily-notes","docs\test-reports",".github\workflows") { New-Item -ItemType File -Path "$d\.gitkeep" -Force | Out-Null }
```

- **`.gitignore`** (VS Code editor, file in the project root):

```gitignore
# Terraform: state and local files (can contain secrets)
.terraform/
*.tfstate
*.tfstate.*
*.tfvars
crash.log

# Python
__pycache__/
*.pyc
.venv/
venv/
.pytest_cache/

# Lambda build packages
*.zip

# Secrets: never commit these
.env
*.pem
*.key
.aws/

# OS files
Thumbs.db
.DS_Store
```

- **README.md** (VS Code editor):

```markdown
# GuardRail AWS

An event-driven self-healing and automated incident response platform for EC2 workloads.

## Problem
Application failures on cloud infrastructure often depend on manual monitoring,
investigation, and recovery. This causes delayed detection, slow troubleshooting,
inconsistent handling, and longer downtime.

## Solution
GuardRail AWS detects EC2 application failures, investigates them, runs approved
recovery runbooks, verifies recovery, notifies the team, and stores a full audit record.

Workflow: DETECT -> INVESTIGATE -> DECIDE -> REMEDIATE -> VERIFY -> NOTIFY -> AUDIT

## Planned Technology Stack
EC2, CloudWatch, EventBridge, Lambda (Python), DynamoDB, Systems Manager,
SNS, IAM, CloudTrail, Terraform, GitHub Actions.

## Status
Work in progress. Day 1: repository setup.
```

- **First commit:**

```powershell
git branch -M main
git add .
git status
git commit -m "Initial project structure, README and gitignore"
git log --oneline
```

- **Observed:** commit `229da12 Initial project structure, README and gitignore`.
- **Explanation:** `git branch -M main` renames master to main. `git add .` stages everything. `git commit -m` saves the snapshot.

### Step 5.5: Create the GitHub repository and push

- **Where:** browser (github.com), then PowerShell.
- **Browser steps:** + (top right), New repository, name `GuardRail-AWS`, **Private**, do **not** tick README / .gitignore / license (you already have them), Create repository.
- **Commands:**

```powershell
git remote add origin https://github.com/<your-username>/GuardRail-AWS.git
git push -u origin main
```

- **Observed:** `git remote -v` showed `origin` pointing to your repository, and `git log` showed `(HEAD -> main, origin/main)`.
- **Explanation:** `remote add origin` tells Git where the online copy lives. `-u` remembers it, so later you can just type `git push`.

### Step 5.6: Day 1 notes

You created `docs/daily-notes/day-01.md` and committed it (`69f9c73 Add Day 1 notes`). The later `git status` showed "nothing to commit, working tree clean" and "up to date with origin/main".

## 6. Commands and Complete Code

All commands and files are in section 5. Quick list:

| Command | Meaning |
|---|---|
| `cd <path>` | Change folder |
| `Get-ChildItem` / `dir` | List files |
| `git init` | Start a repository |
| `git status` | Show changes (changes nothing) |
| `git add .` | Stage all changes |
| `git commit -m "msg"` | Save a snapshot |
| `git push` | Upload commits |
| `git log --oneline` | Short history |
| `git remote -v` | Show remote URL |

## 7. Explanation of Commands and Code

- `New-Item -ItemType File -Path "$d\.gitkeep" -Force`: creates the file and any missing parent folders. `-Force` avoids errors if it exists. `| Out-Null` hides the table of output.
- `.gitignore` lines ending with `/` mean folders. `*.tfstate` matches any file ending in `.tfstate`.
- `git push -u origin main`: `origin` is the nickname of the remote, `main` is the branch.

## 8. Expected Outputs and Verification

| Check | Success looks like |
|---|---|
| `git status` | `nothing to commit, working tree clean` and `up to date with 'origin/main'` |
| `git log --oneline` | Your commits listed, with `HEAD -> main, origin/main` on the newest |
| GitHub page | Your folders and files visible, lock icon shows Private |

## 9. Errors and Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `fatal: not a git repository` | Terminal not inside the project folder | `cd D:\GuardRail-AWS` |
| `'git' is not recognized` | Git not on PATH | Reopen the terminal or reinstall Git |
| `warning: LF will be replaced by CRLF` | Windows line endings | Harmless |
| `remote origin already exists` | Command run twice | `git remote set-url origin <URL>` |
| `.gitignore.txt` created by mistake | Windows hid the extension | Rename to `.gitignore` |

## 10. Architecture and Workflow

Day 1 had no cloud architecture yet. The workflow:

```
Your PC (VS Code + Git)  --git push-->  GitHub (private repo)
```

## 11. Real-World Applications

Every company keeps infrastructure code in Git so that changes are reviewed, tracked and reversible.

## 12. Interview Questions and Answers

**Basic**
1. *What is Git?* A distributed version-control system that saves snapshots of code.
2. *Difference between `git add`, `commit`, `push`?* Stage, save locally, upload.
3. *What is a Region?* A geographic area containing multiple AZs.

**Intermediate**
4. *Why use `.gitignore` in a Terraform project?* To keep state files and variable files, which may hold secrets, out of Git.
5. *Why is the root account dangerous for daily use?* It has unlimited power that IAM policies cannot restrict.
6. *Why do roles beat access keys?* They provide temporary credentials that rotate automatically.

**Advanced**
7. *Why can a budget not protect you fully?* It alerts only, billing data lags, so regular checks and destroying unused resources matter.
8. *Why use Infrastructure as Code?* Repeatability, version control, review before change, easy cleanup.

**Scenario:** *You accidentally pushed a secret to GitHub. What do you do?* Revoke or rotate the secret immediately, because deleting the commit is not enough, then clean history and add it to `.gitignore`.

**Common interview mistakes:** saying "I clicked in the console" without mentioning automation, and forgetting that secrets must never be committed.

**How to explain it:** "I set up a private GitHub repository with a clean folder structure and a `.gitignore` that protects Terraform state and secrets before writing any infrastructure code."

## 13. Quick Revision Notes

- Commit = save point. Push = upload.
- `.gitignore` protects secrets.
- Region = place. AZ = building group inside the place.
- Root account: protect with MFA, avoid daily use. Use roles and least privilege.
- Budgets alert, they do not stop spending.

## 14. Practical Repetition Checklist

- [ ] Open PowerShell, go to the project folder, and run `git status` without help.
- [ ] Create a new file, add, commit, push.
- [ ] Explain what `.gitignore` does.
- [ ] Explain Region versus AZ in your own words.

## 15. Pending Tasks (after Day 1)

- AWS Budget (you chose to skip for now).
- IAM basics in practice.
- Terraform files.

## 16. Next Learning Plan

Terraform provider and variables, then the network (VPC), then security group, IAM role and EC2 code.
