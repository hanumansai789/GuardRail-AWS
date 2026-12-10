# Day 2: Terraform Foundations, Network, Security Group, IAM Role, EC2 Code and AWS Credentials Review

**Date:** Sunday, 29 November 2026 (work session), notes prepared on 1 December 2026
**Project:** GuardRail AWS
**Save this file as:** `D:\GuardRail-AWS\docs\daily-notes\Day-02-Terraform-Network-Security-IAM-EC2-and-Credentials-Review.md`

> Accuracy rule used in these notes: only things you confirmed (by output, screenshot or your own words) are marked as done. Where you confirmed in words but I did not see the output, it says so. **Nothing was deployed to AWS for GuardRail.** No keys, passwords or account IDs are included.

---

## 1. Title and Date

Day 2: wrote and validated the Terraform code for the network, security group, IAM role and EC2 instance (code only), then reviewed AWS credentials and costs and prepared a least-privilege deployer policy.

## 2. Today's Learning Objectives

1. Use the right terminal (PowerShell or VS Code terminal) in the right folder.
2. Learn the Terraform workflow (`fmt`, `init`, `validate`, `plan`, `apply`, `destroy`).
3. Write the Terraform provider and variables.
4. Describe the network in code: VPC, Internet Gateway, public subnet, route table.
5. Describe a locked-down security group.
6. Describe an IAM role and instance profile for Systems Manager.
7. Describe the EC2 instance with security best practices.
8. Review how the AWS CLI is authenticated and the risks of root keys.
9. Review costs and leftover lab resources.
10. Write a least-privilege IAM policy for a Terraform deployer.

## 3. Work Completed (confirmed by you)

| # | Task | Evidence | Status |
|---|---|---|---|
| 1 | Fixed wrong-terminal confusion (Command Prompt, typo, wrong drive) | Screenshot of errors, then PowerShell output | Done |
| 2 | VS Code terminal opened in project folder | Screenshot of `PS D:\GuardRail-AWS\terraform>` | Done |
| 3 | `versions.tf` and `variables.tf` created, `terraform init` and `validate` succeeded | You confirmed, then `dir` showed `.terraform`, `.terraform.lock.hcl` and both files | Done |
| 4 | Provider and variables committed and pushed (`1a6f32c`) | GitHub screenshot showing the files | Done |
| 5 | `network.tf` (VPC, IGW, subnet, route table, association) validated | Screenshot of file and "Success!" | Done |
| 6 | Network code committed and pushed (`48be6f1`) | Terminal screenshot | Done |
| 7 | `security.tf` validated | Screenshot of file and "Success!" | Done |
| 8 | `iam.tf` created | You said "Task 12 completed"; the validate output was **not shown** to me | Confirmed in words only |
| 9 | `ec2.tf` and EC2 variables validated | Screenshot of file and "Success!" | Done |
| 10 | Security group and IAM role committed; EC2 committed and pushed (`9c2fbf4`) | `git log --oneline` screenshot | Done |
| 11 | AWS CLI identity checked | `aws configure list` and `aws sts get-caller-identity` output | Done |
| 12 | Root access key reviewed in console | Screenshot | Done |
| 13 | Free plan credits checked | Screenshot ($145.17, 36 days) | Done |
| 14 | EC2 Global View checked | Screenshot | Done |
| 15 | Lab instances stopped | Your words ("I stopped those instances"), not verified by screenshot | Confirmed in words only |
| 16 | Deployer policy JSON written, validated, committed and pushed (`bd63da1`) | Screenshots | Done |
| 17 | IAM policy `guardrail-deployer-policy` created in the console | You said "1,2,3 done", no screenshot | Confirmed in words only |

**Observed facts worth remembering**
- Terraform version in use: v1.17.1.
- `aws sts get-caller-identity` ended with `:root`, so the CLI was using **root** credentials.
- `aws configure list` showed a default Region of `us-east-1`.
- The console showed **1 root access key**, created about 122 days earlier, last used a few minutes before in `us-east-1` for `ec2` (your own earlier command), status Active.
- You told me MFA is already set up with an authenticator app.
- Credits: $147.36 on 16 Nov, $145.17 on 29 Nov (about $2.19 used). You said the lab work (DevOps lab) used it.
- Global View: 6 instances in 2 Regions, 4 volumes in 2 Regions, 0 Elastic IPs, 0 NAT gateways. The default VPCs in 18 Regions are normal and free.

## 4. Detailed Theory

### 4.1 PowerShell versus Command Prompt

| | PowerShell | Command Prompt (cmd) |
|---|---|---|
| Age | Modern | Legacy |
| Commands | `Get-ChildItem`, `Test-Path`, `New-Item`, also `dir`, `cd` | `dir`, `type` only |
| Change drive | `cd D:\folder` works | Needs `cd /d D:\folder` or typing `D:` first |

Your errors: `ll` is a Linux command (not on Windows), `GaurdRail-AWS` was a typo for `GuardRail-AWS`, and `cd D:\...` without `/d` did not switch drives, so Git said "not a git repository" because you were still in `C:\Users\<you>`.

**Recommendation:** use the **VS Code integrated terminal** (Ctrl + `), which opens in the project folder.

### 4.2 Terraform

- **What:** a tool that reads `.tf` files describing infrastructure and creates it through cloud APIs.
- **Provider:** a plugin that lets Terraform talk to a platform (here `hashicorp/aws`).
- **Resource:** a thing Terraform creates (for example `aws_vpc`).
- **Data source:** a read-only lookup that creates nothing.
- **Variable:** a named setting reused across files (`var.project_name`).
- **Dependency graph:** when one resource references another (`aws_vpc.main.id`), Terraform builds them in the right order.

| Command | What it does | Changes AWS? |
|---|---|---|
| `terraform fmt` | Tidies formatting | No |
| `terraform init` | Downloads providers | No |
| `terraform validate` | Checks syntax and references offline | No |
| `terraform plan` | Previews changes, contacts AWS, needs credentials | No |
| `terraform apply` | Creates or changes resources | **Yes** |
| `terraform destroy` | Deletes resources | **Yes** |

`validate` passing does **not** prove the infrastructure will work. It does not check permissions, quotas or whether a Region or zone is available.

Important lesson: if a folder has no resource code, `validate` still says Success, so always confirm the file exists with `dir`.

### 4.3 AWS network concepts (colony analogy)

| AWS term | Analogy | Meaning |
|---|---|---|
| VPC | Colony with a boundary wall | Your private network |
| CIDR `10.0.0.0/16` | Range of addresses | About 65,000 private addresses |
| Subnet `10.0.1.0/24` | One street | A slice of the VPC inside **one** AZ, about 250 usable addresses |
| Internet Gateway | Main gate | Connects the VPC to the internet |
| Route table | Direction signboard | Says where traffic goes |
| `0.0.0.0/0` | "Any address" | The default route to the internet |
| Security group | Guard at the house door | Stateful firewall on the instance |
| EC2 | The house | A virtual server |

A subnet is **public** only when its route table has a route to the Internet Gateway **and** instances get public IPs.

**Telugu:** VPC అంటే మీ కోసం AWS లో ప్రత్యేక colony. Subnet అంటే ఆ colony లో ఒక వీధి. Route table అంటే దారి చూపే బోర్డు. Security group అంటే ఇంటి గుమ్మం దగ్గర కాపలాదారు.

### 4.4 Security group design

- Security groups are **default deny** and **stateful** (replies to allowed connections are allowed automatically).
- Our design: **no inbound rules** (no public SSH on port 22), outbound only TCP 443 (HTTPS).
- Management will be through **Systems Manager Session Manager**, which needs only an outbound connection and IAM permission.
- When Terraform creates a security group without an outbound rule, it removes AWS's default "allow all outbound", so we add our own.

### 4.5 IAM role, trust policy, instance profile

- **Trust policy:** who may assume (wear) the role. Here: the EC2 service.
- **Permissions policy:** what the role may do. Here: AWS-managed `AmazonSSMManagedInstanceCore`, AWS's standard minimum for Systems Manager.
- **Instance profile:** the holder that attaches a role to an EC2 instance.
- Roles give temporary credentials, so no keys are stored.

### 4.6 EC2 concepts

| Term | Meaning | Our choice |
|---|---|---|
| AMI | Image with the operating system | Latest Amazon Linux 2023 (x86_64), looked up dynamically |
| Instance type | Size | `t3.micro` |
| EBS | Disk | 8 GB `gp3`, encrypted |
| IMDSv2 | Safer instance-metadata access | Required |

Cost facts from AWS documentation (searched on 29 Nov): for accounts created on or after 15 July 2025, free-plan-eligible instance types are `t3.micro`, `t3.small`, `t4g.micro`, `t4g.small`, `c7i-flex.large`, `m7i-flex.large`. Public IPv4 addresses are charged under pay-as-you-go. I did **not** verify the current rate, so check the official pricing page before deployment. A stopped instance costs no compute, but its disk still costs.

### 4.7 AWS credentials and root keys

| Option | Risk | Verdict |
|---|---|---|
| Root access keys | Unlimited power, MFA does not protect API keys | Never |
| IAM user with limited policy | Long-lived keys, reduced by limited permissions | Acceptable for local learning |
| IAM Identity Center (SSO) | Temporary credentials | Safest |
| GitHub OIDC (later, for Actions) | Temporary, no stored keys | Planned |

Safe replacement order: create the limited user first, switch and test the CLI, and **only then** delete the root key.

### 4.8 Least privilege in a policy

Each statement has `Effect`, `Action`, `Resource`, and optional `Condition`. Techniques we used: Region condition, name patterns (`guardrail-*`), a list of approved policies that may be attached (prevents privilege escalation), and limiting `iam:PassRole` to the EC2 service.

## 5. Practical Implementation, Step by Step

### Step 5.1: Open the right terminal

- **Where:** Windows 11.
- **Steps:** Start menu, PowerShell, Enter. Then `code D:\GuardRail-AWS`. In VS Code press **Ctrl + `**.
- **Verify:** the prompt shows `PS D:\GuardRail-AWS>` and `pwd` prints `D:\GuardRail-AWS`.
- **If wrong:** `cd D:\GuardRail-AWS`.

### Step 5.2: `versions.tf` and `variables.tf`

- **Where:** VS Code editor (right-click the `terraform` folder, New File), then VS Code terminal in `D:\GuardRail-AWS\terraform`.
- Code is in section 6.
- **Commands:**

```powershell
terraform fmt
terraform init
terraform validate
```

- **Expected:** `Terraform has been successfully initialized!` and `Success! The configuration is valid.`
- **Observed afterward:** `dir -Force` showed `.terraform` (folder), `.terraform.lock.hcl`, `variables.tf`, `versions.tf`.
- `terraform init` does not touch your AWS account.

### Step 5.3: Commit

```powershell
cd D:\GuardRail-AWS
git status
git add .
git commit -m "Add Terraform provider and variables"
git push
```

Check that `.terraform/` does **not** appear in `git status` (it is ignored) but `.terraform.lock.hcl` is committed. Your GitHub screenshot confirmed this.

### Step 5.4: `network.tf` in pieces

Built in order: VPC (with one variable), then Internet Gateway, then subnet (two more variables), then route table and association. After each part: `terraform fmt` and `terraform validate`. Observed: Success. Committed as "Added VPC, internet gateway, public subnet and route table" (`48be6f1`).

### Step 5.5: `security.tf`

Security group with no inbound rules plus one egress rule for TCP 443. Validated successfully (screenshot).

### Step 5.6: `iam.tf`

Trust policy data block, role, policy attachment, instance profile. You confirmed it complete; I did not see its validate output.

### Step 5.7: `ec2.tf`

Added variables `instance_type` and `root_volume_size_gb`, then `ec2.tf`. Validated successfully (screenshot). Committed ("Add EC2 instance with SSM role, IMDSv2 and encrypted disk", `9c2fbf4`).

**Warning kept throughout:** `terraform plan` and `apply` were **not run**. `plan` needs credentials and contacts AWS.

### Step 5.8: Review AWS CLI identity (read-only)

```powershell
aws configure list
aws sts get-caller-identity
```

- **Observed:** access key and secret key were set (masked), Region `us-east-1`, and the identity ARN ended with `:root`.
- **Meaning:** the CLI held root credentials. Nothing was changed.

### Step 5.9: Review the root access key (console, read-only)

Console, click your account name, Security credentials, Access keys. Observed: one Active key, about 122 days old, last used by your own command. No sign of misuse.

### Step 5.10: Credits and lab resources (read-only)

Credits dropped by about $2.19. You said your DevOps lab used it. Global View showed 6 instances and 4 volumes in 2 Regions, 0 Elastic IPs and 0 NAT gateways. You stopped the instances (confirmed in words). Remember: stopped instances still pay for their disks until terminated.

### Step 5.11: Deployer policy

- **Where:** VS Code terminal and editor.

```powershell
cd D:\GuardRail-AWS
New-Item -ItemType Directory -Path docs\iam -Force
New-Item -ItemType File -Path docs\iam\guardrail-deployer-policy.json -Force
code docs\iam\guardrail-deployer-policy.json
python -m json.tool docs\iam\guardrail-deployer-policy.json
git add docs/iam/guardrail-deployer-policy.json
git commit -m "Add least-privilege IAM policy for Terraform deployer"
git push
```

- **Observed:** the JSON printed back with no error, `dir docs\iam` showed the 2131-byte file, commit `bd63da1` pushed.

### Step 5.12: Prepare the clipboard with your account number (kept out of Git)

The file keeps the placeholder `ACCOUNT_ID`. The real number is substituted only in the clipboard:

```powershell
$id = "<your 12 digits, no dashes>"
$id.Length
(Get-Content docs\iam\guardrail-deployer-policy.json -Raw).Replace("ACCOUNT_ID",$id) | Set-Clipboard
"Placeholder left in clipboard: " + ((Get-Clipboard -Raw) -match "ACCOUNT_ID")
"Account ID present in clipboard: " + (Get-Clipboard -Raw).Contains($id)
```

- **Observed lesson:** your first checks showed True/False the wrong way because the check commands were copied and replaced the clipboard. The fix is to run the copy and the checks in a single paste and not use Ctrl + C in between.
- **Expected:** `False` then `True`.

### Step 5.13: Create the policy in the console

IAM, Policies, Create policy, JSON tab, paste, Next, name `guardrail-deployer-policy`, Create policy. You said this was done. (No screenshot seen.)

## 6. Commands and Complete Code

All files are in `D:\GuardRail-AWS\terraform\` unless noted.

### 6.1 `versions.tf`

```hcl
# Which Terraform version we need, and which provider (plugin) we use
terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source = "hashicorp/aws"
    }
  }
}

# Tell Terraform which region to work in.
# No access keys are written here. We never hardcode secrets.
provider "aws" {
  region = var.aws_region
}
```

### 6.2 `variables.tf` (final version)

```hcl
variable "aws_region" {
  description = "AWS region where GuardRail will be deployed"
  type        = string
  default     = "ap-south-1" # Asia Pacific (Mumbai)
}

variable "project_name" {
  description = "Name prefix used for all GuardRail resources"
  type        = string
  default     = "guardrail"
}

variable "vpc_cidr" {
  description = "IP address range of the GuardRail VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  description = "IP address range of the public subnet"
  type        = string
  default     = "10.0.1.0/24"
}

variable "availability_zone" {
  description = "Availability Zone where the subnet and EC2 will be placed"
  type        = string
  default     = "ap-south-1a"
}

variable "instance_type" {
  description = "EC2 instance size (free-plan eligible)"
  type        = string
  default     = "t3.micro"
}

variable "root_volume_size_gb" {
  description = "Size of the EC2 root disk in GB"
  type        = number
  default     = 8
}
```

### 6.3 `network.tf`

```hcl
# The private network (the "colony") that holds our EC2 server
resource "aws_vpc" "main" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name    = "${var.project_name}-vpc"
    Project = var.project_name
  }
}

# The gate that connects the VPC to the internet
resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name    = "${var.project_name}-igw"
    Project = var.project_name
  }
}

# One public subnet (the "street") in a single Availability Zone
resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = var.public_subnet_cidr
  availability_zone       = var.availability_zone
  map_public_ip_on_launch = true

  tags = {
    Name    = "${var.project_name}-public-subnet"
    Project = var.project_name
  }
}

# Route table: send all internet-bound traffic (0.0.0.0/0) to the gate
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }

  tags = {
    Name    = "${var.project_name}-public-rt"
    Project = var.project_name
  }
}

# Attach the route table to the subnet, which makes the subnet "public"
resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}
```

### 6.4 `security.tf`

```hcl
# Security group for the GuardRail EC2 server (the "guard at the door").
# No inbound rules: we manage the server through Systems Manager Session Manager,
# so port 22 (SSH) is never opened to the internet.
resource "aws_security_group" "app" {
  name        = "${var.project_name}-app-sg"
  description = "GuardRail EC2 - no inbound access, HTTPS outbound only"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name    = "${var.project_name}-app-sg"
    Project = var.project_name
  }
}

# Outbound rule: allow HTTPS (443) so the server can reach AWS services
resource "aws_vpc_security_group_egress_rule" "https_out" {
  security_group_id = aws_security_group.app.id
  description       = "HTTPS to AWS services (SSM, CloudWatch) and package repositories"
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
}
```

### 6.5 `iam.tf`

```hcl
# Trust policy: only the EC2 service may use this role
data "aws_iam_policy_document" "ec2_trust" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

# The role the EC2 server will wear
resource "aws_iam_role" "ec2" {
  name               = "${var.project_name}-ec2-role"
  assume_role_policy = data.aws_iam_policy_document.ec2_trust.json

  tags = {
    Project = var.project_name
  }
}

# Permission: let Systems Manager manage this server (AWS-managed policy)
resource "aws_iam_role_policy_attachment" "ssm_core" {
  role       = aws_iam_role.ec2.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

# Instance profile: the holder that attaches the role to an EC2 instance
resource "aws_iam_instance_profile" "ec2" {
  name = "${var.project_name}-ec2-profile"
  role = aws_iam_role.ec2.name

  tags = {
    Project = var.project_name
  }
}
```

### 6.6 `ec2.tf`

```hcl
# Look up the latest Amazon Linux 2023 image from AWS's public parameter.
# This avoids copying an AMI ID that goes out of date.
data "aws_ssm_parameter" "al2023_ami" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

# The GuardRail application server (the "house")
resource "aws_instance" "app" {
  ami                    = data.aws_ssm_parameter.al2023_ami.insecure_value
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.public.id
  vpc_security_group_ids = [aws_security_group.app.id]
  iam_instance_profile   = aws_iam_instance_profile.ec2.name

  # Require IMDSv2 (more secure way to read instance metadata)
  metadata_options {
    http_tokens = "required"
  }

  # Encrypted 8 GB disk
  root_block_device {
    volume_size = var.root_volume_size_gb
    volume_type = "gp3"
    encrypted   = true
  }

  tags = {
    Name    = "${var.project_name}-app"
    Project = var.project_name
  }
}
```

### 6.7 `docs/iam/guardrail-deployer-policy.json`

(`ACCOUNT_ID` is a placeholder. Never replace it in the saved file.)

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "Ec2AndVpcInMumbaiOnly",
      "Effect": "Allow",
      "Action": "ec2:*",
      "Resource": "*",
      "Condition": {
        "StringEquals": { "aws:RequestedRegion": "ap-south-1" }
      }
    },
    {
      "Sid": "ReadPublicAmiParameter",
      "Effect": "Allow",
      "Action": ["ssm:GetParameter", "ssm:GetParameters"],
      "Resource": "arn:aws:ssm:ap-south-1::parameter/aws/service/ami-amazon-linux-latest/*"
    },
    {
      "Sid": "ManageGuardrailRolesAndProfiles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole",
        "iam:DeleteRole",
        "iam:GetRole",
        "iam:TagRole",
        "iam:UntagRole",
        "iam:UpdateAssumeRolePolicy",
        "iam:ListRolePolicies",
        "iam:ListAttachedRolePolicies",
        "iam:ListInstanceProfilesForRole",
        "iam:CreateInstanceProfile",
        "iam:DeleteInstanceProfile",
        "iam:GetInstanceProfile",
        "iam:TagInstanceProfile",
        "iam:UntagInstanceProfile",
        "iam:AddRoleToInstanceProfile",
        "iam:RemoveRoleFromInstanceProfile"
      ],
      "Resource": [
        "arn:aws:iam::ACCOUNT_ID:role/guardrail-*",
        "arn:aws:iam::ACCOUNT_ID:instance-profile/guardrail-*"
      ]
    },
    {
      "Sid": "AttachOnlyApprovedPolicies",
      "Effect": "Allow",
      "Action": ["iam:AttachRolePolicy", "iam:DetachRolePolicy"],
      "Resource": "arn:aws:iam::ACCOUNT_ID:role/guardrail-*",
      "Condition": {
        "ArnLike": {
          "iam:PolicyARN": [
            "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore",
            "arn:aws:iam::aws:policy/CloudWatchAgentServerPolicy",
            "arn:aws:iam::ACCOUNT_ID:policy/guardrail-*"
          ]
        }
      }
    },
    {
      "Sid": "PassGuardrailRoleToEc2",
      "Effect": "Allow",
      "Action": "iam:PassRole",
      "Resource": "arn:aws:iam::ACCOUNT_ID:role/guardrail-*",
      "Condition": {
        "StringEquals": { "iam:PassedToService": "ec2.amazonaws.com" }
      }
    }
  ]
}
```

## 7. Explanation of Commands and Code

### `versions.tf`
- `required_version = ">= 1.5.0"`: Terraform must be at least this version (you have 1.17.1).
- `source = "hashicorp/aws"`: the official AWS provider plugin.
- `region = var.aws_region`: Region comes from a variable. No credentials are written in code.

### `variables.tf`
- Each block: name, description, type, default. Defaults let Terraform run without extra input.

### `network.tf`
- `aws_vpc.main`: `cidr_block` sets the address range. The two DNS flags allow name resolution inside the VPC, which helps Systems Manager and other AWS services.
- `"${var.project_name}-vpc"`: string interpolation, producing `guardrail-vpc`.
- `aws_internet_gateway.main`: `vpc_id = aws_vpc.main.id` attaches it and creates a dependency (VPC first).
- `aws_subnet.public`: `map_public_ip_on_launch = true` gives new instances a public IP.
- `aws_route_table.public`: the `route` block sends `0.0.0.0/0` to the gateway.
- `aws_route_table_association.public`: links the signboard to the street.

### `security.tf`
- No `ingress` block means no inbound traffic.
- The egress rule allows only TCP 443. `cidr_ipv4 = "0.0.0.0/0"` means any destination, and the port limit keeps it narrow.

### `iam.tf`
- `data "aws_iam_policy_document"` builds the trust policy as JSON and creates nothing in AWS.
- `sts:AssumeRole` plus principal `ec2.amazonaws.com`: only EC2 can wear the role.
- `policy_arn`: an ARN is a unique AWS resource address.
- The instance profile connects the role to EC2.

### `ec2.tf`
- The SSM parameter lookup returns the latest Amazon Linux 2023 AMI ID. `insecure_value` only means "not marked secret", which is correct for a public ID.
- `http_tokens = "required"` enforces IMDSv2.
- `encrypted = true` encrypts the disk.
- No key pair and no inbound rules, so access is through Session Manager.

### Deployer policy
See section 4.8. In short: EC2 only in Mumbai, IAM only for `guardrail-*` names, attachments only from an approved list, `PassRole` only to EC2.

## 8. Expected Outputs and Verification

| Check | Success looks like |
|---|---|
| `terraform fmt` | No output, or file names it fixed |
| `terraform init` | `Terraform has been successfully initialized!` |
| `terraform validate` | `Success! The configuration is valid.` |
| `dir` in `terraform` | Lists `.tf` files, `.terraform.lock.hcl`, `.terraform` |
| `git status` | `working tree clean`, `up to date with 'origin/main'` |
| `python -m json.tool <file>` | JSON printed back, no error |

**Git history seen on 29 Nov:** commits for the Day 1 notes, provider and variables (`1a6f32c`), network (`48be6f1`), security and IAM, EC2 (`9c2fbf4`), then the deployer policy (`bd63da1`).

## 9. Errors and Troubleshooting

| Error | Cause | Fix |
|---|---|---|
| `'ll' is not recognized` | Linux command | Use `dir` or `Get-ChildItem` |
| `The system cannot find the path specified` | Typo `GaurdRail` | Correct spelling |
| `fatal: not a git repository` | Wrong folder (still on C:) | `cd D:\GuardRail-AWS` or `cd /d` in cmd |
| `terraform validate` Success but `network.tf` missing | No code to validate | Confirm file with `dir` |
| `dir : Cannot find path ...\docs\iam` | Folder not created | `New-Item -ItemType Directory -Path docs\iam -Force` |
| Clipboard check showed True/False reversed | Check command was copied and replaced the clipboard | Do copy and checks in one paste |
| `Reference to undeclared input variable` | Variable missing or unsaved | Add to `variables.tf` and save |
| `Unsupported attribute "insecure_value"` (not seen, possible) | Old provider | Run `terraform init -upgrade` or use `.value` |

## 10. Architecture and Workflow

### Network and EC2 as coded (NOT deployed)

```
Internet
   |
[Internet Gateway]  guardrail-igw
   |
[Route table]  0.0.0.0/0 -> IGW
   |
[Public subnet 10.0.1.0/24]  ap-south-1a
   |
[Security group]  no inbound, outbound TCP 443 only
   |
[EC2 t3.micro, Amazon Linux 2023]
   |  uses instance profile -> IAM role guardrail-ec2-role -> AmazonSSMManagedInstanceCore
   +--> reaches Systems Manager over HTTPS (Session Manager, later Run Command)

All of the above sits inside VPC guardrail-vpc 10.0.0.0/16
```

### How Terraform builds it (dependency order)

VPC, then Internet Gateway, subnet and security group, then route table, association, IAM role, instance profile, then the EC2 instance.

### Credential flow plan

```
Root key (risky, to be removed)  -->  IAM user guardrail-deployer + guardrail-deployer-policy  -->  Terraform/AWS CLI
Later: GitHub Actions uses OIDC (temporary credentials, no stored keys)
```

## 11. Real-World Applications

- Real teams describe networks in Terraform so that environments can be recreated identically and destroyed to save cost.
- Locked-down instances managed through Systems Manager avoid exposing SSH, which is a common security finding in audits.
- Deployer identities have scoped policies so that a leaked key has a small blast radius.

## 12. Interview Questions and Answers

**Basic**
1. *What is a VPC?* A logically isolated virtual network in AWS.
2. *What is a subnet?* A range of IPs inside a VPC, tied to one AZ.
3. *What is a security group?* A stateful instance-level firewall.
4. *What does `terraform init` do?* Downloads providers, creates no resources.
5. *PowerShell vs cmd?* PowerShell is the modern object-based shell, cmd is the legacy interpreter.

**Intermediate**
6. *How do you make a subnet public?* Route `0.0.0.0/0` to an Internet Gateway and give instances public IPs.
7. *Why look up the AMI with the SSM parameter?* IDs differ per Region and go stale, the parameter returns the latest.
8. *What is IMDSv2 and why require it?* Session-based metadata access that protects against SSRF-style credential theft.
9. *Role vs access key on EC2?* Roles give temporary, auto-rotating credentials.
10. *Does a stopped EC2 instance cost money?* No compute, but its EBS disk and some network resources still do.
11. *Why not use `0.0.0.0/0` for inbound SSH?* It exposes the server to constant scanning and brute force.

**Advanced**
12. *What is privilege escalation in IAM?* Using permissions to gain more power, for example attaching an administrator policy to a role you control. We prevented it by limiting which policies may be attached.
13. *Why does `terraform validate` not guarantee success?* It checks syntax and references only, not permissions, quotas or live state.
14. *Why are root access keys dangerous even with MFA?* MFA protects console login, not API keys, and root cannot be restricted by IAM policies.
15. *What does `iam:PassRole` control?* Which roles a principal may hand to an AWS service.

**Scenario questions**
- *Your AWS bill is higher than expected. How do you investigate?* Check Bills grouped by service and Region, look for running resources in all Regions (for example EC2 Global View), check forgotten disks and IPs, and set up budgets and anomaly alerts.
- *`aws sts get-caller-identity` shows root. What do you do?* Create a limited identity first, switch the CLI, test it, then deactivate and delete the root key.

**Common interview mistakes:** saying "I opened SSH to the world for convenience", mixing up a policy and a role, and claiming a deployment worked without proof.

**How to explain the project so far:** "I wrote the infrastructure as Terraform: a VPC with a public subnet, a locked-down security group with no inbound rules, an SSM-enabled IAM role and an IMDSv2-enforced encrypted EC2 instance. I validated and version-controlled everything before deploying, and I replaced root credentials with a least-privilege deployer identity."

(No performance numbers yet. Do not claim any until real tests are measured.)

## 13. Quick Revision Notes

- `fmt` tidies, `init` downloads, `validate` checks syntax, `plan` previews, `apply` creates, `destroy` deletes.
- `validate` Success with a missing file proves nothing, always check with `dir`.
- Public subnet = route to IGW + public IPs.
- Security group: default deny, stateful. Ours has no inbound.
- Role = temporary badge, trust policy = who may wear it, instance profile = holder for EC2.
- Root keys: never. Replace first, then delete.
- Account IDs and keys never go into Git.
- Stopped instance: disk still costs. Terminated: free.
- Always set the Region explicitly. Your console showed Stockholm, your CLI defaulted to `us-east-1`, the project is `ap-south-1`.

## 14. Practical Repetition Checklist

- [ ] Open the VS Code terminal in the project folder and prove it with `pwd`.
- [ ] Recreate `versions.tf` and `variables.tf` from memory, run `fmt`, `init`, `validate`.
- [ ] Write the VPC, gateway, subnet, route table and association without looking.
- [ ] Explain why the security group has no inbound rules.
- [ ] Explain trust policy versus permissions policy.
- [ ] Commit and push in three commands and verify on GitHub.
- [ ] Read `aws sts get-caller-identity` and explain what `:root` means.
- [ ] Explain the five statements of the deployer policy.

## 15. Pending Tasks

1. Create the IAM user `guardrail-deployer` (no console access) and attach `guardrail-deployer-policy`. **Not confirmed yet.**
2. Create its access key, configure the CLI with Region `ap-south-1`, and test with `aws sts get-caller-identity`. Never share the key.
3. Only after the test works: deactivate, then delete, the **root** access key.
4. Confirm the lab instances are really stopped (and decide later whether to terminate them).
5. Commit `docs/daily-notes` updates (the Day 2 checkpoint note was not confirmed).
6. Recheck credits (last seen: $145.17, 36 days remaining on 29 Nov; free access ends 3 Jan 2027).
7. Verify the free-plan public IPv4 pricing on the official page before any deployment.
8. First `terraform plan` (needs credentials), then a deployment approval request with cost and security explained, short test session, destroy afterwards.
9. AWS Budget: skipped for now by your choice.

## 16. Next Learning Plan

1. Finish the credentials switch (items 1 to 3 above).
2. Run `terraform plan` and read it line by line.
3. Review the plan together and decide on a short deployment session, with your explicit approval and a cost estimate first.
4. Connect through Session Manager, then build the sample application and its health endpoint.
5. Start monitoring with CloudWatch.

Schedule note: about 33 days of free access remain (to 3 Jan 2027), and the project is roughly 10 to 12 percent complete, so deployment-heavy phases must be done in short deploy, test and destroy sessions.
