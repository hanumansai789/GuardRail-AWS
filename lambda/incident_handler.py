"""GuardRail incident handler, step 3: decide, restart the app,
record the incident and send an alert."""
import json
import logging
import os
import sys
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

EXPECTED_ALARM = os.environ.get("EXPECTED_ALARM", "guardrail-app-process-down")
RUNBOOK_NAME = os.environ.get("RUNBOOK_NAME", "guardrail-restart-app")
TABLE_NAME = os.environ.get("INCIDENT_TABLE", "guardrail-incidents")
TOPIC_ARN = os.environ.get("ALERT_TOPIC_ARN", "")


def dry_run():
    return os.environ.get("DRY_RUN", "false").lower() == "true"


def parse_event(event):
    detail = event.get("detail", {})
    state = detail.get("state", {})
    metrics = detail.get("configuration", {}).get("metrics", [])
    dimensions = {}
    if metrics:
        dimensions = metrics[0].get("metricStat", {}).get("metric", {}).get("dimensions", {})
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


def send_restart_command(instance_id):
    import boto3  # imported here so local tests do not need boto3

    ssm = boto3.client("ssm")
    response = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName=RUNBOOK_NAME,
        Comment="GuardRail automated restart",
        TimeoutSeconds=60,
    )
    return response["Command"]["CommandId"]


def build_record(incident, decision, result, request_id):
    instance_id = incident["instance_id"] or "unknown"
    alarm_time = incident["timestamp"] or "unknown"
    return {
        "incident_id": instance_id + "#" + alarm_time,
        "alarm_name": incident["alarm_name"] or "unknown",
        "instance_id": instance_id,
        "alarm_time": alarm_time,
        "decision": decision,
        "action": result.get("action", "none"),
        "command_id": result.get("command_id", "none"),
        "error": result.get("error", "none"),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "request_id": request_id,
    }


def save_record(record):
    import boto3

    boto3.resource("dynamodb").Table(TABLE_NAME).put_item(Item=record)


def send_alert(record):
    import boto3

    subject = "GuardRail: " + record["action"] + " on " + record["instance_id"]
    boto3.client("sns").publish(
        TopicArn=TOPIC_ARN,
        Subject=subject[:100],
        Message=json.dumps(record, indent=2),
    )


def lambda_handler(event, context):
    incident = parse_event(event)
    decision = decide(incident)
    logger.info("incident=%s decision=%s", json.dumps(incident), decision)
    result = {"incident": incident, "decision": decision}

    if decision == "restart_app":
        if dry_run():
            result["action"] = "dry_run_no_command_sent"
        else:
            try:
                result["command_id"] = send_restart_command(incident["instance_id"])
                result["action"] = "restart_command_sent"
            except Exception as exc:  # log it, do not crash the handler
                logger.error("restart command failed: %s", exc)
                result["action"] = "restart_failed"
                result["error"] = str(exc)
        logger.info("action=%s", result["action"])

    if decision.startswith("ignore"):
        return result

    request_id = getattr(context, "aws_request_id", "local-test")
    record = build_record(incident, decision, result, request_id)
    result["record"] = record

    if dry_run():
        result["recorded"] = "dry_run_nothing_saved"
        result["alert"] = "dry_run_nothing_sent"
        return result

    try:
        save_record(record)
        result["recorded"] = "saved"
    except Exception as exc:
        logger.error("saving the record failed: %s", exc)
        result["recorded"] = "save_failed"

    if TOPIC_ARN:
        try:
            send_alert(record)
            result["alert"] = "sent"
        except Exception as exc:
            logger.error("sending the alert failed: %s", exc)
            result["alert"] = "send_failed"
    else:
        result["alert"] = "no_topic_configured"

    logger.info("recorded=%s alert=%s", result["recorded"], result["alert"])
    return result


if __name__ == "__main__":
    os.environ["DRY_RUN"] = "true"  # never call AWS from your PC
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(lambda_handler(json.load(f), None), indent=2))