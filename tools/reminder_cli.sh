#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 4 ]; then
  echo "usage: reminder_cli.sh create <telegram_user_id> <title> <message> <run_at_iso>" >&2
  exit 1
fi

COMMAND="$1"
TELEGRAM_USER_ID="$2"
TITLE="$3"
MESSAGE="$4"
RUN_AT_ISO="${5:-}"

HELPER="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/create_and_schedule_reminder.sh"

case "$COMMAND" in
  create)
    if [ -z "$RUN_AT_ISO" ]; then
      echo "usage: reminder_cli.sh create <telegram_user_id> <title> <message> <run_at_iso>" >&2
      exit 1
    fi
    exec bash "$HELPER" "$TELEGRAM_USER_ID" "$TITLE" "$MESSAGE" "$RUN_AT_ISO"
    ;;
  *)
    echo "unknown command: $COMMAND" >&2
    exit 1
    ;;
esac
