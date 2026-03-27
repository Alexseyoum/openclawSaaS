#!/usr/bin/env bash
set -euo pipefail

USER_ID="${1:-}"
ARTIFACT_TYPE="${2:-}"
STATUS="${3:-success}"
NOTES="${4:-}"

if [ -z "$USER_ID" ] || [ -z "$ARTIFACT_TYPE" ]; then
  echo "usage: log_request_for_user.sh <user_id> <artifact_type> [status] [notes]" >&2
  exit 1
fi

ARTIFACT_TYPE="$(python3 /home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/validate_billing_event_type.py "$ARTIFACT_TYPE")"
PLAN="$(python3 /home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/resolve_customer_plan.py "$USER_ID")"

python3 /home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/log_usage_event.py \
  --user-id "$USER_ID" \
  --channel telegram \
  --plan "$PLAN" \
  --artifact-type "$ARTIFACT_TYPE" \
  --request-count 1 \
  --input-tokens 0 \
  --output-tokens 0 \
  --estimated-cost-usd 0 \
  --status "$STATUS" \
  --notes "$NOTES"
