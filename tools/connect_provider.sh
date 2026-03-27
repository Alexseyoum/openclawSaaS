#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 5 ]; then
  echo "usage: connect_provider.sh <github|vercel|x> <telegram_user_id> <display_name> <account_label> <token> [external_account_id]" >&2
  exit 1
fi

PROVIDER="$1"
TELEGRAM_USER_ID="$2"
DISPLAY_NAME="$3"
ACCOUNT_LABEL="$4"
TOKEN="$5"
EXTERNAL_ACCOUNT_ID="${6:-}"

VENV_PY="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.venv/bin/python"
HELPER="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/vault_helper.py"

case "$PROVIDER" in
  github)
    CMD="connect_github"
    ;;
  vercel)
    CMD="connect_vercel"
    ;;
  x)
    CMD="connect_x"
    ;;
  *)
    echo "unsupported provider: $PROVIDER" >&2
    exit 1
    ;;
esac

exec "$VENV_PY" "$HELPER" "$CMD" "$TELEGRAM_USER_ID" "$DISPLAY_NAME" "$ACCOUNT_LABEL" "$TOKEN" "$EXTERNAL_ACCOUNT_ID"
