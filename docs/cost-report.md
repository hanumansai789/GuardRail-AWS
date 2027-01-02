# Cost report

Date: 20 Dec 2026. Region: ap-south-1 (Mumbai). The account is on the AWS Free plan, so usage is paid from credits.

## What the Billing page shows
- 19 and 20 Dec: USD 0.00 for every service.
- Credits are used instead of money. Readings from the Free Plan page:

| Date | Credits left | Days left |
|---|---|---|
| 17 Dec | 159 | 18 |
| 20 Dec | 155 | 15 |

That is 4 credits in 3 days (about 1.3 per day). Two readings only, so this is a rough guide, not a forecast.

## What runs
| Resource | Notes | Cost status |
|---|---|---|
| EC2 t3.micro, 8 GB root volume | running since 10 Dec, kept on by choice | paid from credits |
| CloudWatch alarms | 4 (process down, disk high, memory high, app unhealthy) | AWS lists 10 free alarm metrics; the Billing page showed 0 |
| CloudWatch custom metrics | 4 (memory, disk, process count, app health) | free allowance not confirmed |
| Lambda (128 MB, 30 s timeout) | runs only when an alarm fires | not checked individually |
| DynamoDB table, SNS topic | very small | not checked individually |
| CloudTrail trail, S3 bucket | first copy of management events is free; 365-day expiry on logs | not checked individually |
| Systems Manager (Run Command, Session Manager) | used for recovery and access | no separate charge expected |

## Left out on purpose
No NAT Gateway, no load balancer, no database server, no public SSH, no data events in CloudTrail.

## Still to confirm
- Whether an hourly charge applies to the instance public IPv4 address (check the official VPC pricing page).
- The free allowance and price for custom metrics (official CloudWatch pricing page).
- The CloudWatch line on the Billing page after a few more days.

## Ending the project
Everything is code, so `terraform destroy` removes the stack (including stored audit logs). Plan: destroy before the Free plan ends on 3 Jan 2027, after the final evidence is saved. This needs a fresh, explicit approval at that time.

## Update 22 Dec 2026

- Free Plan page: 153.36 credits and 14 days left. Earlier readings: 159 credits (17 Dec) and 155 (20 Dec). Credits are not a straight countdown (they were higher on 17 Dec than on 12 Dec), so no daily cost is calculated from them.
- Billing page showed USD 0.00 for every service on 19 Dec; usage is paid from credits. It was not re-read on 22 Dec.
- The server (t3.micro) has been running since 10 Dec by choice. It stops costing anything only after terraform destroy, which needs a fresh approval and is planned before the plan ends on 3 Jan 2027.
- Public IPv4: the instance has one public IPv4 address. It sits in a public subnet so the Systems Manager agent can reach AWS without a NAT Gateway. The security group has no inbound rules; access is only through Session Manager.
- AWS says the Free Tier includes 750 hours per month of public IPv4 address use (listed as 12 month free) and charges 0.005 US dollars per address per hour beyond that. One always-on server is about 744 hours in a 31-day month. Whether the newer credit-based Free Plan follows the same allowance is NOT confirmed. If no allowance applied, one address would cost about 3.72 US dollars for a 31-day month at that price.
- Added since the first version of this report: an SQS dead-letter queue. AWS lists 1 million free SQS requests per month for every customer; this project's use is far below that.
- Still not confirmed: the free allowance for CloudWatch custom metrics (agent metrics and the app_health probe), and CloudTrail storage in S3.
- Source: AWS What's New, February 2024, "AWS Free Tier now includes 750 hours of free Public IPv4 addresses" (aws.amazon.com/about-aws/whats-new/2024/02/aws-free-tier-750-hours-free-public-ipv4-addresses/).

## Final update 2 Jan 2027

- The stack was destroyed on 2 Jan 2027 with `terraform destroy` (a saved plan of 41 resources, approved before the apply).
- Checks afterwards: `terraform state list` printed nothing, no `guardrail-` alarms remain, the instance shows `terminated`, and no SQS queues are listed. The deployer user is not allowed to list DynamoDB tables, so the table was not checked directly; Terraform's empty state covers it.
- Left behind on purpose: the deployer IAM user and its three policies (created by hand, not by Terraform).
- Stored audit logs and incident records were deleted with the stack (the bucket was created with `force_destroy`).
- The Billing page and Free Plan credits were not re-read after the destroy yet.
