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