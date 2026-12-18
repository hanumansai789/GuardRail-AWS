# Evidence 01: CloudTrail shows the automation (not a human) restarted the app

Date: 18 Dec 2026. Source: CloudTrail Event history (Mumbai), management event. Account IDs and keys deliberately left out.

## The CloudTrail event (selected fields)
| Field | Value |
|---|---|
| eventTime | 2026-12-18T02:27:16Z |
| eventSource / eventName | ssm.amazonaws.com / SendCommand |
| userIdentity type | AssumedRole (role guardrail-incident-lambda-role, session guardrail-incident-handler) |
| issuer | AWS::Lambda::Function (guardrail-incident-handler) |
| userAgent | Boto3, exec-env AWS_Lambda_python3.12 |
| documentName | guardrail-restart-app |
| commandId | 35435e81-69a3-49c3-b1aa-d243c7b0ea88 |
| readOnly / managementEvent | false / true |

## Cross-check with the other two records (Test 07)
| Record | Value | Source |
|---|---|---|
| Alarm time | 02:27:10.2 | Incident record (email) |
| SendCommand call | 02:27:16 | CloudTrail (alarm to call: about 5.8 s) |
| App service started | 02:27:16 | systemd journal |
| command_id in the incident record | 35435e81-69a3-49c3-b1aa-d243c7b0ea88 | Incident record, identical to CloudTrail commandId |

## What this proves
The restart command was issued by the Lambda's IAM role, not by a person: no user identity, no console session. The same command ID appears in CloudTrail and in the incident record.

## Limits
- Event history keeps 90 days of management events, per Region. A trail would be needed for longer retention.
- CloudTrail times have 1 second resolution.