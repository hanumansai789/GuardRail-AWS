#!/bin/bash
# GuardRail health probe: report app_health (1 = answered, 0 = did not answer) to CloudWatch.
TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 60")
ID=$(curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/instance-id)
if curl -fsS --max-time 3 http://127.0.0.1:8080/health > /dev/null; then V=1; else V=0; fi
aws cloudwatch put-metric-data --region ap-south-1 --namespace GuardRail --metric-name app_health --dimensions InstanceId="$ID" --value "$V"
