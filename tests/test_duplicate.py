"""Local test of the duplicate-prevention lock (no AWS needed)."""
import json
import os
import sys

os.environ["DRY_RUN"] = "false"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "lambda"))
import incident_handler as h  # noqa: E402

with open(os.path.join(ROOT, "tests", "sample_alarm_event.json"), encoding="utf-8") as f:
    EVENT = json.load(f)

calls = {"send": 0, "saved": [], "alerts": 0, "released": 0}


def fake_send(instance_id, runbook):
    calls["send"] += 1
    return "cmd-test"


def fake_send_fail(instance_id, runbook):
    raise RuntimeError("ssm down")


def fake_verify(instance_id, command_id):
    return "verified_ok"


def fake_save(record):
    calls["saved"].append(record)


def fake_alert(record):
    calls["alerts"] += 1
    return "sent"


def fake_release(instance_id, runbook):
    calls["released"] += 1


def lock_ok(instance_id, runbook):
    return True


def lock_taken(instance_id, runbook):
    return False


def lock_broken(instance_id, runbook):
    raise RuntimeError("table unavailable")


h.send_runbook_command = fake_send
h.verify_command = fake_verify
h.save_record = fake_save
h.send_alert = fake_alert
h.release_lock = fake_release


def run(lock):
    calls.update({"send": 0, "saved": [], "alerts": 0, "released": 0})
    h.acquire_lock = lock
    return h.lambda_handler(EVENT, None)


def check(name, condition):
    print(("PASS " if condition else "FAIL ") + name)
    if not condition:
        sys.exit(1)


r = run(lock_ok)
check("first alarm runs the runbook", calls["send"] == 1 and r["verify"] == "verified_ok")
r = run(lock_taken)
check("duplicate alarm is skipped", calls["send"] == 0 and r["decision"] == "skip_duplicate_recent_run")
check("skipped duplicate is still recorded", len(calls["saved"]) == 1 and calls["saved"][0]["action"] == "skipped_duplicate")
check("skipped duplicate sends no email", calls["alerts"] == 0)
r = run(lock_broken)
check("lock error does not block recovery", calls["send"] == 1)
h.send_runbook_command = fake_send_fail
r = run(lock_ok)
check("failed send expires the lock", r["action"] == "runbook_failed" and calls["released"] == 1)
print("ALL_PASS")
