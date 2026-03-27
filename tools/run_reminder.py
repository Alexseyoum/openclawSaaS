#!/usr/bin/env python3
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

LOG_PATH = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.state/reminders/reminder.log")

def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: run_reminder.py <reminder_json_path>")

    reminder_path = Path(sys.argv[1])
    if not reminder_path.exists():
        raise SystemExit(f"reminder file not found: {reminder_path}")

    data = json.loads(reminder_path.read_text(encoding="utf-8"))
    run_at = datetime.fromisoformat(data["run_at"])
    now = datetime.now(timezone.utc).astimezone(run_at.tzinfo)

    if data.get("status") != "scheduled":
        print(json.dumps({"status": "skipped", "reason": "not_scheduled", "id": data.get("id")}, indent=2))
        return

    if now < run_at:
        print(json.dumps({"status": "skipped", "reason": "not_due_yet", "id": data.get("id")}, indent=2))
        return

    completed_at = datetime.now(timezone.utc).astimezone(run_at.tzinfo).isoformat()
    data["status"] = "completed"
    data["completed_at"] = completed_at
    reminder_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps({
            "completed_at": completed_at,
            "id": data["id"],
            "telegram_user_id": data["telegram_user_id"],
            "title": data["title"],
            "message": data["message"],
        }) + "\n")

    print(json.dumps({
        "status": "completed",
        "id": data["id"],
        "telegram_user_id": data["telegram_user_id"],
        "title": data["title"],
        "message": data["message"],
        "completed_at": completed_at,
    }, indent=2))

if __name__ == "__main__":
    main()
