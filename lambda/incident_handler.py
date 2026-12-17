"""GuardRail incident handler: decide, restart, verify, record, alert."""
import json
import logging
import os
import time
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

EXPECTED_ALARM = os.environ.get("EXPECTED_ALARM", "guardrail-app-process-down")
RUNBOOK_NAME = os.environ.get("RUNBOOK_NAME", "guardrail-restart-app")
INCIDENT_TABLE = os.environ.get("INCIDENT_TABLE", "guardrail-incidents")
ALERT_TOPIC_ARN = os.environ.get("ALERT_TOPIC_ARN", "")
VERIFY_SECONDS = int(os.environ.get("VERIFY_SECONDS", "15"))


def parse_event(event):
    detail = event.get("detail", {})
    state = detail.get("state", {})
    try:
        dims = detail["configuration"]["metrics"][0]["metricStat"]["metric"]["dimensions"]
    except (KeyError, IndexError, TypeError):
        dims = {}
    return {
        "alarm_name": detail.get("alarmName"),
        "state": state.get("value"),
        "alarm_time": state.get("timestamp"),
        "instance_id": dims.get("InstanceId") if isinstance(dims, dict) else None,
    }


def decide(info):
    if info["alarm_name"] != EXPECTED_ALARM:
        return "ignore_unknown_alarm"
    if info["state"] != "ALARM":
        return "ignore_not_in_alarm"
    if not info["instance_id"]:
        return "reject_missing_instance_id"
    return "restart_app"


def send_restart_command(instance_id):
    import boto3

    ssm = boto3.client("ssm")
    response = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName=RUNBOOK_NAME,
        TimeoutSeconds=60,
    )
    return response["Command"]["CommandId"]


def verify_command(instance_id, command_id):
    import boto3

    ssm = boto3.client("ssm")
    deadline = time.time() + VERIFY_SECONDS
    status = "Pending"
    while time.time() < deadline:
        time.sleep(2)
        try:
            result = ssm.get_command_invocation(CommandId=command_id, InstanceId=instance_id)
            status = result["Status"]
        except Exception as exc:
            code = getattr(exc, "response", {}).get("Error", {}).get("Code", type(exc).__name__)
            status = "Error_" + code
        if status == "Success":
            return "verified_ok"
        if status in ("Failed", "TimedOut", "Cancelled"):
            return "verify_failed_" + status
    return "verify_timeout_" + status


def build_record(info, decision, action, command_id, verify, error, request_id):
    return {
        "incident_id": f"{info['instance_id']}#{info['alarm_time']}",
        "alarm_name": info["alarm_name"],
        "instance_id": info["instance_id"],
        "alarm_time": info["alarm_time"],
        "decision": decision,
        "action": action,
        "verify": verify,
        "command_id": command_id,
        "error": error,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "request_id": request_id,
    }


def save_record(record):
    import boto3

    boto3.resource("dynamodb").Table(INCIDENT_TABLE).put_item(Item=record)


def send_alert(record):
    if not ALERT_TOPIC_ARN:
        return "no_topic_configured"
    import boto3

    subject = f"GuardRail: {record['action']} / {record['verify']} on {record['instance_id']}"[:100]
    boto3.client("sns").publish(
        TopicArn=ALERT_TOPIC_ARN,
        Subject=subject,
        Message=json.dumps(record, indent=2),
    )
    return "sent"


def lambda_handler(event, context):
    info = parse_event(event)
    decision = decide(info)
    logger.info("incident=%s decision=%s", json.dumps(info), decision)
    if decision != "restart_app":
        return {"decision": decision}

    dry_run = os.environ.get("DRY_RUN", "false").lower() == "true"
    request_id = getattr(context, "aws_request_id", "local-test")
    command_id = "none"
    error = "none"
    verify = "not_run"

    if dry_run:
        action = "dry_run_no_command_sent"
        verify = "dry_run_not_checked"
    else:
        try:
            command_id = send_restart_command(info["instance_id"])
            action = "restart_command_sent"
        except Exception as exc:
            action = "restart_failed"
            error = str(exc)[:200]
            logger.error("restart command failed: %s", exc)
        if action == "restart_command_sent":
            try:
                verify = verify_command(info["instance_id"], command_id)
            except Exception as exc:
                verify = "verify_error"
                error = str(exc)[:200]
                logger.error("verify failed: %s", exc)
    logger.info("action=%s verify=%s", action, verify)

    record = build_record(info, decision, action, command_id, verify, error, request_id)

    if dry_run:
        recorded = "dry_run_nothing_saved"
        alert = "dry_run_nothing_sent"
    else:
        try:
            save_record(record)
            recorded = "saved"
        except Exception as exc:
            recorded = "save_failed"
            logger.error("save failed: %s", exc)
        try:
            alert = send_alert(record)
        except Exception as exc:
            alert = "send_failed"
            logger.error("alert failed: %s", exc)
    logger.info("recorded=%s alert=%s", recorded, alert)

    return {
        "decision": decision,
        "action": action,
        "verify": verify,
        "recorded": recorded,
        "alert": alert,
        "record": record,
    }


if __name__ == "__main__":
    import sys

    os.environ["DRY_RUN"] = "true"
    with open(sys.argv[1], encoding="utf-8") as f:
        sample_event = json.load(f)
    print(json.dumps(lambda_handler(sample_event, None), indent=2))