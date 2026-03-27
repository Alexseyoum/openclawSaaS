#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ]; then
  echo "usage: tesfa_ops.sh <command> <telegram_user_id> [args...]" >&2
  exit 1
fi

CMD="$1"
TELEGRAM_USER_ID="$2"
shift 2 || true

BASE="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools"
PYTHON_BIN="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.venv/bin/python"
ASSERT_ROLE="$BASE/assert_role.py"

case "$CMD" in
  ship_github)
    exec bash "$BASE/github_ship.sh" "$TELEGRAM_USER_ID" "$@"
    ;;
  deploy_vercel)
    exec bash "$BASE/vercel_deploy.sh" "$TELEGRAM_USER_ID" "$@"
    ;;
  smoke_test)
    exec node "$BASE/playwright-smoke/smoke_test.js" "$@"
    ;;
  create_reminder)
    exec bash "$BASE/reminder_cli.sh" create "$TELEGRAM_USER_ID" "$@"
    ;;
  resolve_role)
    exec "$PYTHON_BIN" "$BASE/resolve_user_context.py" "$TELEGRAM_USER_ID"
    ;;
  admin_check)
    exec "$PYTHON_BIN" "$ASSERT_ROLE" "$TELEGRAM_USER_ID" admin
    ;;
  *)
    echo "unknown tesfa_ops command: $CMD" >&2
    exit 1
    ;;
esac
