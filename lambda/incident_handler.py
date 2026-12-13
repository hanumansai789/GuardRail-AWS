"""GuardRail incident handler, step 2: parse the alarm event, decide,
and ask Systems Manager to restart the app."""
import json
import logging
import os
import sys

logger = logging.getLogger()
logger.setLevel(logging.INFO)

EXPECTED_ALARM = os.environ.get("EXPECTED_ALARM", "guardrail-app-process-down")
RUNBOOK_NAME = os.environ.get("RUNBOOK_NAME", "guardrail-restart-app")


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

    return result


if __name__ == "__main__":
    os.environ["DRY_RUN"] = "true"  # never call AWS from your PC
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(lambda_handler(json.load(f), None), indent=2))