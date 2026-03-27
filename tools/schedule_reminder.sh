#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ]; then
  echo "usage: schedule_reminder.sh <reminder_json_path> <run_at_iso>" >&2
  exit 1
fi

REMINDER_PATH="$1"
RUN_AT_ISO="$2"

if [ ! -f "$REMINDER_PATH" ]; then
  echo "reminder file not found: $REMINDER_PATH" >&2
  exit 1
fi

JOB_RUNNER="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/run_reminder_job.sh"

MINUTE="$(date -d "$RUN_AT_ISO" '+%M')"
HOUR="$(date -d "$RUN_AT_ISO" '+%H')"
DAY="$(date -d "$RUN_AT_ISO" '+%d')"
MONTH="$(date -d "$RUN_AT_ISO" '+%m')"

CRON_CMD="$JOB_RUNNER $REMINDER_PATH"
CRON_LINE="$MINUTE $HOUR $DAY $MONTH * $CRON_CMD"

( (crontab -l 2>/dev/null || true) | grep -F -v "$REMINDER_PATH" || true; echo "$CRON_LINE" ) | crontab -

echo "$CRON_LINE"
