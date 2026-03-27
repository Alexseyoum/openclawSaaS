#!/usr/bin/env python3
import json
import sys
import uuid
from pathlib import Path
from datetime import datetime, timezone

REMINDER_DIR = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.state/reminders")

def main():
    if len(sys.argv) < 5:
        raise SystemExit("usage: create_reminder.py <telegram_user_id> <title> <message> <run_at_iso>")

    telegram_user_id = sys.argv[1]
    title = sys.argv[2]
    message = sys.argv[3]
    run_at_iso = sys.argv[4]

    try:
        run_at = datetime.fromisoformat(run_at_iso)
    except ValueError:
        raise SystemExit("run_at_iso must be ISO-8601, e.g. 2026-03-25T09:00:00+03:00")

    if run_at.tzinfo is None:
        raise SystemExit("run_at_iso must include timezone offset")

    created_at = datetime.now(timezone.utc).astimezone(run_at.tzinfo)
    reminder_id = f"reminder-{uuid.uuid4().hex[:12]}"

    REMINDER_DIR.mkdir(parents=True, exist_ok=True)
    path = REMINDER_DIR / f"{reminder_id}.json"

    payload = {
        "id": reminder_id,
        "telegram_user_id": telegram_user_id,
        "title": title,
        "message": message,
        "run_at": run_at.isoformat(),
        "status": "scheduled",
        "created_at": created_at.isoformat(),
        "completed_at": None,
    }

    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))

if __name__ == "__main__":
    main()
