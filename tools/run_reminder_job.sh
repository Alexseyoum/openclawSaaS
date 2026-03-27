#!/usr/bin/env bash
set -euo pipefail

REMINDER_PATH="$1"
PYTHON_BIN="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.venv/bin/python"
RUNNER="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/run_reminder.py"
CRON_LOG="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.state/reminders/cron.log"

mkdir -p /home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.state/reminders

"$PYTHON_BIN" "$RUNNER" "$REMINDER_PATH" >> "$CRON_LOG" 2>&1
