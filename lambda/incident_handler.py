"""GuardRail incident handler, step 1: parse the alarm event and decide. No AWS calls yet."""
import json
import logging
import os
import sys

logger = logging.getLogger()
logger.setLevel(logging.INFO)

EXPECTED_ALARM = os.environ.get("EXPECTED_ALARM", "guardrail-app-process-down")


def parse_event(event):
    detail = event.get("detail", {})
    state = detail.get("state", {})
    metrics = detail.get("configuration", {}).get("metrics", [])
    dimensions = {}
    if metrics:
        dimensions = (
            metrics[0].get("metricStat", {}).get("metric", {}).get("dimensions", {})
        )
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


def lambda_handler(event, context):
    incident = parse_event(event)
    decision = decide(incident)
    logger.info("incident=%s decision=%s", json.dumps(incident), decision)
    return {"incident": incident, "decision": decision}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(lambda_handler(json.load(f), None), indent=2))
        