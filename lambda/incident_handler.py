"""GuardRail incident handler: decide, run the right runbook, verify, record, alert."""
import json
import logging
import os
import time
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# alarm name -> runbook (Systems Manager document) to run
RUNBOOKS = {
    "guardrail-app-process-down": os.environ.get("RUNBOOK_NAME", "guardrail-restart-app"),
    "guardrail-disk-high": os.environ.get("DISK_RUNBOOK_NAME", "guardrail-clean-disk"),

    "guardrail-memory-high": os.environ.get("MEMORY_RUNBOOK_NAME", "guardrail-relieve-memory"),
    "guardrail-app-unhealthy": os.environ.get("HANG_RUNBOOK_NAME", "guardrail-restart-app"),
}
INCIDENT_TABLE = os.environ.get("INCIDENT_TABLE", "guardrail-incidents")
ALERT_TOPIC_ARN = os.environ.get("ALERT_TOPIC_ARN", "")
VERIFY_SECONDS = int(os.environ.get("VERIFY_SECONDS", "15"))
LOCK_SECONDS = int(os.environ.get("LOCK_SECONDS", "300"))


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
    if info["alarm_name"] not in RUNBOOKS:
        return "ignore_unknown_alarm"
    if info["state"] != "ALARM":
        return "ignore_not_in_alarm"
    if not info["instance_id"]:
        return "reject_missing_instance_id"
    return "run_runbook"


def send_runbook_command(instance_id, runbook):
    import boto3

    ssm = boto3.client("ssm")
    response = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName=runbook,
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


def build_record(info, decision, runbook, action, command_id, verify, error, request_id):
    return {
        "incident_id": f"{info['instance_id']}#{info['alarm_time']}",
        "alarm_name": info["alarm_name"],
        "instance_id": info["instance_id"],
        "alarm_time": info["alarm_time"],
        "decision": decision,
        "runbook": runbook,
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


def acquire_lock(instance_id, runbook):
    """Write a short-lived lock; return False if this runbook ran for this instance recently."""
    import boto3
    from botocore.exceptions import ClientError

    now = int(time.time())
    try:
        boto3.resource("dynamodb").Table(INCIDENT_TABLE).put_item(
            Item={
                "incident_id": f"lock#{instance_id}#{runbook}",
                "expires_at": now + LOCK_SECONDS,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            },
            ConditionExpression="attribute_not_exists(incident_id) OR expires_at < :now",
            ExpressionAttributeValues={":now": now},
        )
        return True
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
            return False
        raise


def release_lock(instance_id, runbook):
    """Expire the lock at once (used when the command could not be sent)."""
    try:
        import boto3

        boto3.resource("dynamodb").Table(INCIDENT_TABLE).put_item(
            Item={
                "incident_id": f"lock#{instance_id}#{runbook}",
                "expires_at": 0,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }
        )
    except Exception as exc:
        logger.error("release lock failed: %s", exc)


def skip_duplicate(info, runbook, request_id):
    record = build_record(info, "skip_duplicate_recent_run", runbook, "skipped_duplicate", "none", "not_run", "none", request_id)
    try:
        save_record(record)
        recorded = "saved"
    except Exception as exc:
        recorded = "save_failed"
        logger.error("save failed: %s", exc)
    logger.info("skipped duplicate runbook=%s recorded=%s", runbook, recorded)
    return {
        "decision": "skip_duplicate_recent_run",
        "runbook": runbook,
        "action": "skipped_duplicate",
        "verify": "not_run",
        "recorded": recorded,
        "alert": "not_sent_duplicate",
        "record": record,
    }
    if not ALERT_TOPIC_ARN:
        return "no_topic_configured"
    import boto3

    subject = f"GuardRail: {record['alarm_name']} {record['verify']} on {record['instance_id']}"[:100]
    boto3.client("sns").publish(
        TopicArn=ALERT_TOPIC_ARN,
        Subject=subject,
        Message=json.dumps(record, indent=2),
    )
    return "sent"


def send_alert(record):
    if not ALERT_TOPIC_ARN:
        return "no_topic_configured"
    import boto3

    subject = f"GuardRail: {record['alarm_name']} {record['verify']} on {record['instance_id']}"[:100]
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
    if decision != "run_runbook":
        return {"decision": decision}

    runbook = RUNBOOKS[info["alarm_name"]]
    dry_run = os.environ.get("DRY_RUN", "false").lower() == "true"
    request_id = getattr(context, "aws_request_id", "local-test")
    command_id = "none"
    error = "none"
    verify = "not_run"

    if not dry_run:
        try:
            got_lock = acquire_lock(info["instance_id"], runbook)
        except Exception as exc:
            got_lock = True  # fail open: a lock problem must never block a recovery
            logger.error("lock check failed, continuing: %s", exc)
        if not got_lock:
            return skip_duplicate(info, runbook, request_id)

    if dry_run:
        action = "dry_run_no_command_sent"
        verify = "dry_run_not_checked"
    else:
        try:
            command_id = send_runbook_command(info["instance_id"], runbook)
            action = "runbook_command_sent"
        except Exception as exc:
            action = "runbook_failed"
            error = str(exc)[:200]
            logger.error("runbook command failed: %s", exc)
            release_lock(info["instance_id"], runbook)
        if action == "runbook_command_sent":
            try:
                verify = verify_command(info["instance_id"], command_id)
            except Exception as exc:
                verify = "verify_error"
                error = str(exc)[:200]
                logger.error("verify failed: %s", exc)
    logger.info("runbook=%s action=%s verify=%s", runbook, action, verify)

    record = build_record(info, decision, runbook, action, command_id, verify, error, request_id)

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
        "runbook": runbook,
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