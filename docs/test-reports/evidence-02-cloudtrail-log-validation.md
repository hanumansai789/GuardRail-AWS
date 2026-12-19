# Evidence 02: CloudTrail log file validation passed

Date: 19 Dec 2026 (UTC). Source: `aws cloudtrail validate-logs` run from the deployer profile. Account IDs, ARNs and bucket paths deliberately left out.

## What was checked
CloudTrail log file validation was enabled on the trail `guardrail-trail` (Mumbai, management events). CloudTrail writes signed digest files that hold hashes of the log files. The command downloads the digests, checks their signatures with CloudTrail's public keys, recomputes the hash of every log file and compares.

## Result
| Item | Value |
|---|---|
| Period requested | 2026-12-19T02:45:00Z to 2026-12-19T04:09:12Z |
| Period with results | 2026-12-19T02:45:00Z to 2026-12-19T03:48:32Z |
| Digest files | 2/2 valid |
| Log files | 12/12 valid |
| Invalid or missing | none reported |

## What this proves
No log file in the checked period was modified or deleted after CloudTrail delivered it, and the digests were signed by CloudTrail.

## Limits
- It covers only the period that had digests when the command ran (up to 03:48 UTC). Later logs are validated by running the command again.
- It proves the logs were not changed after delivery; it does not prove they contain every event that ever happened (a trail only records what happens after it is created, in one region, management events only).
- The first run was refused with AccessDenied on `cloudtrail:ListPublicKeys`; that read-only action was added to the separate CloudTrail deployer policy (v2) before this run.
