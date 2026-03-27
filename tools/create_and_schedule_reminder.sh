#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 4 ]; then
  echo "usage: create_and_schedule_reminder.sh <telegram_user_id> <title> <message> <run_at_iso>" >&2
  exit 1
fi

TELEGRAM_USER_ID="$1"
TITLE="$2"
MESSAGE="$3"
RUN_AT_ISO="$4"

PYTHON_BIN="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.venv/bin/python"
CREATE_SCRIPT="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/create_reminder.py"
SCHEDULE_SCRIPT="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/schedule_reminder.sh"
REMINDER_DIR="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.state/reminders"

CREATE_OUTPUT="$("$PYTHON_BIN" "$CREATE_SCRIPT" "$TELEGRAM_USER_ID" "$TITLE" "$MESSAGE" "$RUN_AT_ISO")"
REMINDER_ID="$(printf '%s' "$CREATE_OUTPUT" | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")"
REMINDER_PATH="$REMINDER_DIR/${REMINDER_ID}.json"

bash "$SCHEDULE_SCRIPT" "$REMINDER_PATH" "$RUN_AT_ISO" >/dev/null

python3 - <<PY
import json
print(json.dumps({
  "status": "scheduled",
  "reminder_id": "$REMINDER_ID",
  "title": "$TITLE",
  "message": "$MESSAGE",
  "run_at": "$RUN_AT_ISO",
  "reminder_path": "$REMINDER_PATH"
}, indent=2))
PY
