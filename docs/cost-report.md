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
