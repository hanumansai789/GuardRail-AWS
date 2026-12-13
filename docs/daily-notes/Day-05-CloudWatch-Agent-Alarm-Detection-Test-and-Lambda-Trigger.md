# Day 5: CloudWatch Agent, Alarm, First Detection Test and the Lambda Trigger

**Project:** GuardRail AWS (Event-Driven Self-Healing and Automated Incident Response Platform for EC2 Workloads)
**Date:** 12 December 2026 (all times below are UTC unless written as IST)
**Region:** ap-south-1 (Mumbai)
**Learner:** Hanuman Sai (4th-year B.Tech CSE)
**Rule used all day:** nothing is created, changed or deleted in AWS without an explicit "Approve".

> Honesty note: only things the learner showed (screenshots) or said are recorded as done. Items marked **(by word only)** or **(not seen)** are explained in section 15.

---

## 1. Title, date and scope

Day 5 is the day GuardRail learned to **detect**. The CloudWatch Agent was started on the server, three metrics reached CloudWatch, an alarm was created with Terraform, and the first controlled failure produced a **measured detection time of 164 seconds**. In the evening the trigger half of the automation was built and deployed: an EventBridge rule, a Lambda function, its role, its log group and the permission that connects them. The Lambda only **logs a decision** for now. It restarts nothing.

---

## 2. Objectives of the day

1. Configure and start the CloudWatch Agent and see its data in CloudWatch.
2. Write the first alarm as Terraform code and deploy it with approval.
3. Measure detection time with a controlled failure, using two independent timestamps.
4. Keep a written test report in the repo.
5. Write the incident handler logic and test it locally with a fake event.
6. Extend the deployer's permissions narrowly (twice) and prove each with a real call.
7. Plan and deploy the EventBridge rule, Lambda function, role, log group and permission.

---

## 3. Work completed (confirmed)

| # | Work | Evidence |
|---|---|---|
| 1 | Agent started | Status `running`, `configstatus: configured`, start time 11:03:32 UTC, log: "Everything is ready. Begin running and processing data." |
| 2 | Metrics arrived in CloudWatch | Namespace `GuardRail` in Mumbai, 3 metric groups (memory, disk, process) |
| 3 | App-process metric trustworthy | `procstat_lookup_pid_count` = **1**, `pid_finder` = `native` |
| 4 | Alarm code written | `monitoring.tf`, `terraform validate` Success |
| 5 | Deployer policy **Version 2** (alarm permissions) | Policy versions tab showed 2 versions (v2 Default). `describe-alarms` returned `[]` |
| 6 | Alarm deployed | Plan `1 to add` (saved), approved, `Apply complete! Resources: 1 added, 0 changed, 0 destroyed` |
| 7 | Alarm states | `INSUFFICIENT_DATA`, then `OK` (History: 11:36:15 created, 11:38:10 to OK) |
| 8 | **Test 01** (stop the app) | Service log and alarm history (section 8) |
| 9 | Test report saved to Git | `docs/test-reports/test-01-app-stopped-detection.md`, commit `9e60987` |
| 10 | EventBridge event pattern written | `monitoring/eventbridge-alarm-pattern.json`, `JSON_OK` |
| 11 | Lambda handler written and tested locally | ALARM gave `restart_app`, OK gave `ignore_not_in_alarm` |
| 12 | Pattern and handler saved to Git | Commit `b29f4cc` |
| 13 | Event layout checked against AWS documentation | Official example uses the same field names |
| 14 | Deployer policy **Version 3** (Lambda, EventBridge, logs, role attach, pass role) | `describe-rule` and `get-function` for a missing name both returned `ResourceNotFoundException` (the success case) |
| 15 | Policy v3 saved to Git | Commit `9cf638d` (1 file changed, 88 insertions) |
| 16 | `incident.tf` planned | `Plan: 7 to add, 0 to change, 0 to destroy`, saved |
| 17 | Incident handler deployed after approval | `terraform state list` shows all 7 new resources, Lambda `Active` and `python3.12`, rule `ENABLED` |
| 18 | Credits checked | $142.69 and 23 days (Free plan status screenshot, 12 Dec) |
| 19 | Progress estimate | About 38 percent complete |

---

## 4. Theory (explained simply)

**CloudWatch Agent.** A program on the server that measures things the hypervisor cannot see from outside (memory, disk, a named process) and sends them to CloudWatch. The server's IAM role must allow it (`CloudWatchAgentServerPolicy`).

**Metric, namespace, dimension.** A metric is a measured number over time. A namespace is the folder (`GuardRail`). Dimensions are labels (`InstanceId`, `pattern`, `pid_finder`) that split one metric into separate series. An alarm must use **exactly** the same dimensions as the real metric, or it watches nothing.

**procstat.** The agent feature that looks for a process by a text pattern in its command line. `pid_count` is how many matching processes exist: 1 means running, 0 means down.

**Alarm.** CloudWatch evaluates a metric against a rule. States: `OK`, `ALARM`, `INSUFFICIENT_DATA`. A new alarm needs a couple of evaluation periods of data first.

**`treat_missing_data = "breaching"`.** If no data arrives, count it as failure. A silent, dead server must not look healthy.

**Why a crash may not trigger this alarm.** systemd restarts a crashed app in about 4 seconds, faster than the alarm's 2 periods. Stopping the service keeps it down long enough to test.

**MTTD.** Mean time to detect: failure start to detection. Measured from two independent sources (the service log for the stop, the alarm history for the detection) so the number is defensible.

**EventBridge.** A serverless event bus. AWS services publish events. A **rule** with an **event pattern** matches events and sends them to a **target**. A CloudWatch alarm state change is such an event.

**Lambda.** Small code that runs only when triggered. It needs an **execution role** (its identity) and a **resource permission** that says who may call it.

**Least-privilege growth.** The deployer user started narrow. Each new capability was added only when a task needed it, as a **new policy version** (IAM keeps up to 5, so rollback is one click).

---

## 5. Practical steps (in order)

### 5.1 Agent
1. Install the package (done on Day 4), write the config file, check it is valid JSON.
2. Start with `fetch-config`, check status and the agent log.
3. In the console: CloudWatch, All metrics, namespace `GuardRail`, open the process metric, read the value (1).

### 5.2 Alarm
1. Write `monitoring.tf`, run `terraform fmt` and `terraform validate`, confirm with `dir`.
2. The deployer could not create alarms, so propose a narrow permission and **get approval**.
3. Edit the policy in the console (new version), verify with `describe-alarms` (`[]`).
4. Plan saved (`1 to add`), approval, apply, verify state.

### 5.3 Test 01 (detection)
1. Check the alarm is `OK` and the app is `active`.
2. Stop the service, write down the time.
3. Poll the alarm state until `ALARM`.
4. Restore the service by hand.
5. Read the alarm **History** tab for exact timestamps.

### 5.4 Event-driven pieces
1. Write the event pattern, check JSON.
2. Write `lambda/incident_handler.py` and `tests/sample_alarm_event.json`, run locally for both cases.
3. Check the real event layout in AWS's documentation.
4. Approval for policy v3, apply in the console, verify with two read-only calls.
5. Write `incident.tf`, `terraform init` (new `archive` provider), validate, saved plan (`7 to add`).
6. Approval, apply, verify with `terraform state list`, `get-function`, `describe-rule`.

---

## 6. Commands and full code

### 6.1 Agent (Session Manager terminal)
```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json -s
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
sudo tail -n 5 /opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log
```

### 6.2 Agent configuration (reference copy, verify against the file on your server)
The file lives on the server at `/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json` and is **not yet in the repo** (pending item). Its settings were: collection interval 60 seconds, namespace `GuardRail`, `InstanceId` appended as a dimension, memory used percent, disk used percent for `/`, and a process-count check for the pattern `/opt/guardrail/app.py`. A file with those settings looks like this:
```json
{
  "agent": { "metrics_collection_interval": 60 },
  "metrics": {
    "namespace": "GuardRail",
    "append_dimensions": { "InstanceId": "${aws:InstanceId}" },
    "metrics_collected": {
      "mem": { "measurement": ["mem_used_percent"] },
      "disk": { "measurement": ["used_percent"], "resources": ["/"] },
      "procstat": [
        { "pattern": "/opt/guardrail/app.py", "measurement": ["pid_count"] }
      ]
    }
  }
}
```

### 6.3 `terraform/monitoring.tf`
```hcl
resource "aws_cloudwatch_metric_alarm" "app_process_down" {
  alarm_name          = "${var.project_name}-app-process-down"
  alarm_description   = "GuardRail: the sample app process is not running"
  namespace           = "GuardRail"
  metric_name         = "procstat_lookup_pid_count"
  statistic           = "Minimum"
  period              = 60
  evaluation_periods  = 2
  datapoints_to_alarm = 2
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"

  dimensions = {
    InstanceId = aws_instance.app.id
    pattern    = "/opt/guardrail/app.py"
    pid_finder = "native"
  }

  tags = { Project = var.project_name }
}
```

### 6.4 Deployer policy Version 2 (two statements added after `"Statement": [`)
```json
    {
      "Sid": "ManageGuardrailAlarms",
      "Effect": "Allow",
      "Action": [
        "cloudwatch:PutMetricAlarm",
        "cloudwatch:DeleteAlarms",
        "cloudwatch:TagResource",
        "cloudwatch:UntagResource",
        "cloudwatch:ListTagsForResource"
      ],
      "Resource": "arn:aws:cloudwatch:ap-south-1:*:alarm:guardrail-*"
    },
    {
      "Sid": "ReadAlarms",
      "Effect": "Allow",
      "Action": "cloudwatch:DescribeAlarms",
      "Resource": "*"
    },
```

### 6.5 Test 01 commands
PowerShell:
```powershell
aws cloudwatch describe-alarms --alarm-names guardrail-app-process-down --region ap-south-1 --query "MetricAlarms[0].StateValue" --output text
```
Session Manager terminal:
```bash
date -u +%T
sudo systemctl stop guardrail-app
systemctl is-active guardrail-app
# later, to restore:
date -u +%T
sudo systemctl start guardrail-app
systemctl is-active guardrail-app
curl -s http://127.0.0.1:8080/health
sudo journalctl -u guardrail-app -n 15 --no-pager
```

### 6.6 `monitoring/eventbridge-alarm-pattern.json`
```json
{
  "source": ["aws.cloudwatch"],
  "detail-type": ["CloudWatch Alarm State Change"],
  "detail": {
    "alarmName": ["guardrail-app-process-down"],
    "state": {
      "value": ["ALARM"]
    }
  }
}
```

### 6.7 `lambda/incident_handler.py`
```python
"""GuardRail incident handler, step 1: parse the alarm event and decide. No AWS calls yet."""
import json
import logging
import os
import sys

logger = logging.getLogger()
logger.setLevel(logging.INFO)

EXPECTED_ALARM = os.environ.get("EXPECTED_ALARM", "guardrail-app-process-down")


def parse_event(event):
    detail = event.get("detail", {})
    state = detail.get("state", {})
    metrics = detail.get("configuration", {}).get("metrics", [])
    dimensions = {}
    if metrics:
        dimensions = (
            metrics[0].get("metricStat", {}).get("metric", {}).get("dimensions", {})
        )
    return {
        "alarm_name": detail.get("alarmName"),
        "state": state.get("value"),
        "reason": state.get("reason"),
        "timestamp": state.get("timestamp"),
        "instance_id": dimensions.get("InstanceId"),
    }


def decide(incident):
    if incident["alarm_name"] != EXPECTED_ALARM:
        return "ignore_unknown_alarm"
    if incident["state"] != "ALARM":
        return "ignore_not_in_alarm"
    if not incident["instance_id"]:
        return "reject_missing_instance_id"
    return "restart_app"


def lambda_handler(event, context):
    incident = parse_event(event)
    decision = decide(incident)
    logger.info("incident=%s decision=%s", json.dumps(incident), decision)
    return {"incident": incident, "decision": decision}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(lambda_handler(json.load(f), None), indent=2))
```

### 6.8 `tests/sample_alarm_event.json` (fake event, made-up instance ID)
```json
{
  "version": "0",
  "source": "aws.cloudwatch",
  "detail-type": "CloudWatch Alarm State Change",
  "region": "ap-south-1",
  "detail": {
    "alarmName": "guardrail-app-process-down",
    "state": {
      "value": "ALARM",
      "reason": "Threshold Crossed: 2 out of the last 2 datapoints were less than the threshold (1.0).",
      "timestamp": "2026-12-12T11:47:10.000+0000"
    },
    "previousState": { "value": "OK" },
    "configuration": {
      "metrics": [
        {
          "id": "m1",
          "metricStat": {
            "metric": {
              "namespace": "GuardRail",
              "name": "procstat_lookup_pid_count",
              "dimensions": {
                "InstanceId": "i-0123456789abcdef0",
                "pattern": "/opt/guardrail/app.py",
                "pid_finder": "native"
              }
            },
            "period": 60,
            "stat": "Minimum"
          },
          "returnData": true
        }
      ]
    }
  }
}
```
Local run:
```powershell
cd D:\GuardRail-AWS
python lambda\incident_handler.py tests\sample_alarm_event.json
```

### 6.9 Deployer policy Version 3 (six statements added after `"Statement": [`)
```json
    {
      "Sid": "ManageGuardrailLambda",
      "Effect": "Allow",
      "Action": [
        "lambda:CreateFunction",
        "lambda:DeleteFunction",
        "lambda:GetFunction",
        "lambda:GetFunctionConfiguration",
        "lambda:GetFunctionCodeSigningConfig",
        "lambda:UpdateFunctionCode",
        "lambda:UpdateFunctionConfiguration",
        "lambda:ListVersionsByFunction",
        "lambda:GetPolicy",
        "lambda:AddPermission",
        "lambda:RemovePermission",
        "lambda:TagResource",
        "lambda:UntagResource",
        "lambda:ListTags"
      ],
      "Resource": "arn:aws:lambda:ap-south-1:*:function:guardrail-*"
    },
    {
      "Sid": "ManageGuardrailEventRules",
      "Effect": "Allow",
      "Action": [
        "events:PutRule",
        "events:DeleteRule",
        "events:DescribeRule",
        "events:EnableRule",
        "events:DisableRule",
        "events:PutTargets",
        "events:RemoveTargets",
        "events:ListTargetsByRule",
        "events:TagResource",
        "events:UntagResource",
        "events:ListTagsForResource"
      ],
      "Resource": "arn:aws:events:ap-south-1:*:rule/guardrail-*"
    },
    {
      "Sid": "ManageGuardrailLogGroups",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:DeleteLogGroup",
        "logs:PutRetentionPolicy",
        "logs:TagResource",
        "logs:UntagResource",
        "logs:ListTagsForResource",
        "logs:TagLogGroup",
        "logs:ListTagsLogGroup"
      ],
      "Resource": [
        "arn:aws:logs:ap-south-1:*:log-group:/aws/lambda/guardrail-*",
        "arn:aws:logs:ap-south-1:*:log-group:/aws/lambda/guardrail-*:*"
      ]
    },
    {
      "Sid": "ReadLogGroups",
      "Effect": "Allow",
      "Action": "logs:DescribeLogGroups",
      "Resource": "*"
    },
    {
      "Sid": "AttachLambdaLoggingPolicyOnly",
      "Effect": "Allow",
      "Action": ["iam:AttachRolePolicy", "iam:DetachRolePolicy"],
      "Resource": "arn:aws:iam::*:role/guardrail-*",
      "Condition": {
        "ArnEquals": {
          "iam:PolicyARN": "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
        }
      }
    },
    {
      "Sid": "PassRoleToLambda",
      "Effect": "Allow",
      "Action": "iam:PassRole",
      "Resource": "arn:aws:iam::*:role/guardrail-incident-*",
      "Condition": {
        "StringEquals": { "iam:PassedToService": "lambda.amazonaws.com" }
      }
    },
```
Verification (both must say `ResourceNotFoundException`, which is the success case):
```powershell
aws events describe-rule --name guardrail-does-not-exist --region ap-south-1 --profile guardrail-deployer
aws lambda get-function --function-name guardrail-does-not-exist --region ap-south-1 --profile guardrail-deployer
```

### 6.10 `terraform/incident.tf`
```hcl
# GuardRail incident handler: Lambda, its role, logs, and the EventBridge trigger.

data "archive_file" "incident_handler" {
  type        = "zip"
  source_file = "${path.module}/../lambda/incident_handler.py"
  output_path = "${path.module}/incident_handler.zip"
}

resource "aws_iam_role" "incident_lambda" {
  name = "${var.project_name}-incident-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = { Project = var.project_name }
}

resource "aws_iam_role_policy_attachment" "incident_lambda_logs" {
  role       = aws_iam_role.incident_lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_cloudwatch_log_group" "incident_lambda" {
  name              = "/aws/lambda/${var.project_name}-incident-handler"
  retention_in_days = 7

  tags = { Project = var.project_name }
}

resource "aws_lambda_function" "incident_handler" {
  function_name    = "${var.project_name}-incident-handler"
  role             = aws_iam_role.incident_lambda.arn
  runtime          = "python3.12"
  handler          = "incident_handler.lambda_handler"
  filename         = data.archive_file.incident_handler.output_path
  source_code_hash = data.archive_file.incident_handler.output_base64sha256
  timeout          = 10
  memory_size      = 128

  environment {
    variables = {
      EXPECTED_ALARM = aws_cloudwatch_metric_alarm.app_process_down.alarm_name
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.incident_lambda,
    aws_iam_role_policy_attachment.incident_lambda_logs,
  ]

  tags = { Project = var.project_name }
}

resource "aws_cloudwatch_event_rule" "alarm_to_lambda" {
  name          = "${var.project_name}-alarm-to-incident-handler"
  description   = "Send GuardRail app-process alarm events to the incident handler"
  event_pattern = file("${path.module}/../monitoring/eventbridge-alarm-pattern.json")

  tags = { Project = var.project_name }
}

resource "aws_cloudwatch_event_target" "incident_lambda" {
  rule      = aws_cloudwatch_event_rule.alarm_to_lambda.name
  target_id = "incident-handler"
  arn       = aws_lambda_function.incident_handler.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.incident_handler.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.alarm_to_lambda.arn
}
```
Commands:
```powershell
cd D:\GuardRail-AWS\terraform
$env:AWS_PROFILE = "guardrail-deployer"
terraform init
terraform fmt
terraform validate
terraform plan "-out=guardrail.tfplan"
terraform show -no-color guardrail.tfplan | Select-String "will be created|Plan:"
terraform apply guardrail.tfplan
terraform state list
aws lambda get-function --function-name guardrail-incident-handler --region ap-south-1 --profile guardrail-deployer --query "Configuration.[FunctionName,Runtime,State,Handler]" --output table
aws events describe-rule --name guardrail-alarm-to-incident-handler --region ap-south-1 --profile guardrail-deployer --query "[Name,State]" --output table
```

---

## 7. Explanation of the important parts

| Part | Meaning |
|---|---|
| `statistic = "Minimum"`, `threshold = 1`, `LessThanThreshold` | Alarm when the lowest value in a minute is below 1, meaning 0 processes |
| `period = 60`, `evaluation_periods = 2`, `datapoints_to_alarm = 2` | Needs 2 bad minutes in a row, so a one-off blip does not trigger it |
| `treat_missing_data = "breaching"` | No data counts as failure |
| `"Resource": "arn:aws:...:guardrail-*"` | The deployer can only touch things whose names start with `guardrail-` |
| `ReadAlarms` with `"*"` | `DescribeAlarms` cannot be narrowed to one alarm |
| `iam:PolicyARN` condition | The deployer can attach only one named policy to Lambda roles, so it cannot grant itself admin power |
| `iam:PassedToService` | A role can be handed only to Lambda, not to any service |
| `assume_role_policy` | "Only the Lambda service may use this role" |
| `retention_in_days = 7` | Old logs are deleted, so storage stays tiny |
| `source_code_hash` | Fingerprint so Terraform redeploys when the code changes |
| `source_arn` in the permission | Only this one rule can invoke the function |
| `.get(...)` in `parse_event` | Returns nothing instead of crashing when a field is missing |

---

## 8. Expected and observed outputs

### Test 01: app stopped, alarm detection (single run)

| Event | Time (UTC) | Source |
|---|---|---|
| Alarm created | 11:36:15 | Alarm history |
| Alarm Insufficient data to OK | 11:38:10 | Alarm history |
| **App stopped (T0)** | **11:44:26** | systemd journal ("Stopping guardrail-app.service") |
| **Alarm OK to ALARM** | **11:47:10** | Alarm history |
| App restored by hand | 11:54:00 | systemd journal ("Started guardrail-app.service") |
| Alarm ALARM to OK | 11:56:10 | Alarm history |

- **Detection time (MTTD): 11:47:10 minus 11:44:26 = 2 min 44 s = 164 seconds.**
- **Alarm recovery after the manual restore: 11:56:10 minus 11:54:00 = 2 min 10 s = 130 seconds.**
- It is **one run**. Detection time depends on where the stop lands in the 60-second reporting cycle, so more runs will give a range.
- The restore was **manual**. This measures detection only. GuardRail has no automated recovery yet.

### Other checks

| Check | Expected | Observed |
|---|---|---|
| Agent status | `running`, `configured` | Matched |
| Metrics in CloudWatch | 3 groups under `GuardRail` | Matched |
| Process metric | 1 | `procstat_lookup_pid_count` = 1 |
| Local handler with `ALARM` | `restart_app` | Matched |
| Local handler with `OK` | `ignore_not_in_alarm` | Matched |
| `describe-alarms` before the alarm existed | `[]` | Matched |
| `describe-rule` / `get-function` for a missing name | `ResourceNotFoundException` | Matched (permission works) |
| `incident.tf` plan | `Plan: 7 to add, 0 to change, 0 to destroy` | Matched |
| State list | 7 new resources | All 7 present |
| Lambda | `Active`, `python3.12`, `incident_handler.lambda_handler` | Matched |
| Rule | `ENABLED` | Matched |

---

## 9. Errors, surprises and lessons

| Surprise | Cause | Lesson |
|---|---|---|
| New alarm showed `INSUFFICIENT_DATA` | It needs a few minutes of data | Normal. It became `OK` after about 2 minutes |
| History tab photo had no timestamp column | The table was cut off at the screen edge | Zoom out or expand the row to read exact times |
| Safety scan printed one hit in `versions.tf` | My pattern included the word `SECRET`, and an existing comment says "We never hardcode secrets" | Harmless. A scan hit still has to be opened and read |
| `git log` stuck on `(END)` (again) | Git's pager | Press `q`, or use `git --no-pager log` |
| Lambda table scrolled out of view in a screenshot | Long terminal output | Rerun the command, or use `terraform state list` as a second proof |
| `incident_handler.zip` appeared as a new file in VS Code | Build output | `.gitignore` already had `*.zip` (lines 17 and 30, a harmless duplicate) |
| Policy edits and `ResourceNotFound` | The deployer cannot read what it has no permission for | A "not found" answer proves the permission worked |

No `AccessDenied` happened during the deployment of the alarm or the incident handler.

---

## 10. Architecture after Day 5

```
EC2 (guardrail-app service)
   |  CloudWatch Agent every 60 s: memory, disk, process count
   v
CloudWatch metrics  (namespace GuardRail)
   |
   v
Alarm guardrail-app-process-down
   (Minimum of procstat_lookup_pid_count < 1 for 2 of 2 minutes; missing data = breaching)
   |  state changes go to EventBridge
   v
EventBridge rule guardrail-alarm-to-incident-handler
   (only: source aws.cloudwatch, our alarm, state ALARM)
   |
   v
Lambda guardrail-incident-handler (python3.12)
   - role guardrail-incident-lambda-role (can only write logs)
   - logs to /aws/lambda/guardrail-incident-handler (7-day retention)
   - today: parses the event and LOGS "decision=restart_app". Restarts nothing.

Still to build: Systems Manager restart, verification, DynamoDB incident records, SNS notification.
```

---

## 11. Real-world use

- Agent-based metrics are how operations teams see memory, disk and process health.
- Alarms to EventBridge to Lambda is a common pattern for auto-remediation, ticketing and chat notifications.
- Two independent timestamps for MTTD is how incident reviews avoid arguing about numbers.
- Growing permissions as new policy versions, each with a stated reason and a rollback, is how auditable least-privilege works in practice.
- Logging the decision before acting is a basic audit trail for automation.

---

## 12. Interview questions and answers

1. **How do you confirm a monitoring pipeline works end to end?** Check the data at the destination (the metric in CloudWatch), not only that the sender is running.
2. **What does `treat_missing_data = "breaching"` do, and why use it?** Missing data counts as failure, so a dead agent or server cannot look healthy.
3. **Why must metric dimensions match exactly?** A metric with different dimensions is a different metric, so the alarm would watch nothing.
4. **How did you measure detection time?** The stop time from the service log and the state-change time from the alarm history. My first run showed 164 seconds, and I explained it from the 60-second agent interval and the two evaluation periods.
5. **Why is one measurement not enough?** Detection varies with where the failure lands in the cycle, so I repeat the test and report a range.
6. **Why did a simple crash not trigger the alarm?** systemd restarted the app in about 4 seconds, faster than two evaluation minutes, so I stopped the service to simulate a longer outage.
7. **What is the EventBridge flow for this project?** Alarm state change event, rule with an event pattern, Lambda target.
8. **Why does the Lambda permission name a `source_arn`?** Otherwise any rule in the account could invoke the function.
9. **Why give the Lambda its own role?** Each workload gets only what it needs, so one compromise does not expose everything.
10. **Why did the deployer need new permissions, and how did you add them safely?** Terraform needed actions on new services. I added only those actions, limited to `guardrail-*` names and one region, as a new policy version with a rollback, after explicit approval, and verified with a real call.
11. **Why is `ResourceNotFoundException` a pass in a permission test?** It proves authorization succeeded and only the object is missing.
12. **Why does the rule match only `ALARM`?** The automation should act on failure, not on recovery.
13. **Why log the decision before acting?** It creates an audit trail of what the automation decided and why.
14. **Why set log retention?** Logs cost money to store forever.

---

## 13. Quick revision

- Agent: package, config file, `fetch-config ... -s`, status `running`, then check the console.
- Process metric `procstat_lookup_pid_count`: 1 = up, 0 = down.
- Alarm: 60 s period, 2 of 2 periods, below 1, missing = breaching.
- **MTTD 164 s (single run), alarm recovery 130 s (manual restore).**
- Detection is not recovery. Recovery was manual and is the next phase.
- Policy versions: v1 (base), v2 (alarms), v3 (Lambda, EventBridge, logs). Rollback = set an older version as default.
- `incident.tf` = 7 resources. Lambda only logs a decision.
- A `ResourceNotFound` reply to a made-up name proves the permission works.
- Never commit `.tfstate`, `.tfplan` or `.zip`. Commit `.terraform.lock.hcl`.

---

## 14. Repetition checklist (redo from memory)

- [ ] Start the agent and find the 3 metrics in CloudWatch
- [ ] Read the process metric value
- [ ] Write the alarm in Terraform, validate, plan, apply with approval
- [ ] Run a detection test and read both timestamps from independent sources
- [ ] Write the test report with honest notes
- [ ] Write the event pattern and check it is valid JSON
- [ ] Run the handler locally for `ALARM` and `OK`
- [ ] Add permissions as a new policy version, and verify with one allowed and one `ResourceNotFound` call
- [ ] Plan `incident.tf`, read the counts, apply the saved plan
- [ ] Verify with `terraform state list`, `get-function` and `describe-rule`
- [ ] Explain every statement in the deployer policy

---

## 15. Pending items

**Not confirmed or not seen (do not treat as done):**
- Root access key is **Inactive (by word only)**. It is not deleted. Delete later, with approval.
- Lab EC2 instances are **Stopped (by word only)**. Their disks still cost a little. The decision about them belongs to the learner.
- Fleet Manager "Online" was **by word only**.
- The final `Apply complete! Resources: 7 added` line for `incident.tf` was **not seen**. The state list, the Lambda table and the rule state prove the result.
- The **Policy versions** screenshot for Version 3 was **not seen**. The two `ResourceNotFoundException` calls prove those permissions work. The logs, role-attach and pass-role statements were applied but not individually tested.
- The `JSON_OK` result for the repo copy of policy v3 was **not seen**. Commit `9cf638d` was pushed.
- The **commit of `incident.tf`**, `.gitignore` and `.terraform.lock.hcl` (Task 47) was **not confirmed** at the time of writing.

**Still to do:**
- Test 02: stop the app and read the Lambda's log to see that the real alarm event arrives and decides `restart_app`.
- Copy the agent configuration from the server into the repo.
- Check **Billing** for real CloudWatch, Lambda and EventBridge charges. EventBridge pricing for same-account AWS service events was **not confirmed** from AWS's pricing page.
- Systems Manager restart action, verification step, DynamoDB incident table, SNS notification.
- Automate the server setup (app, service, agent) so a destroyed server rebuilds itself.
- Remove the duplicate `*.tfplan` and `*.zip` lines in `.gitignore` (optional).
- Push these Day 4 and Day 5 notes to GitHub.

**Credits:** $142.69 and 23 days remaining on 12 Dec (Free plan status screenshot). Since 7 Dec ($144.23) about $1.54 was used. Free access ends 3 Jan 2027. The EC2 has been running since 10 Dec (estimated at about $0.42 per day, which is an estimate, not an AWS figure).

---

## 16. Next plan

1. **Test 02:** stop the app again, wait for `ALARM`, and read the Lambda's log. Record the alarm-to-Lambda delay.
2. **Remediation:** give the Lambda a narrowly scoped way to ask Systems Manager to start the app (new role permission, new deployer permissions, each with an approval request first).
3. **Verification:** check the health after the restart and measure **MTTR** end to end.
4. **Record and notify:** DynamoDB incident record and an SNS message.
5. **Then:** repeat tests for a range, the other failure scenarios, CloudTrail, GitHub Actions with OIDC, README, cost report.

**Progress estimate:** about 38 percent (12 Dec). About 22 days remain to 3 Jan 2027.
