#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 2 ]; then
  echo "usage: x_post.sh <telegram_user_id> <text>" >&2
  exit 1
fi

TELEGRAM_USER_ID="$1"
TEXT="$2"

ENV_FILE="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.env"
VENV_PY="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.venv/bin/python"
VAULT_HELPER="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/vault_helper.py"

if [ ! -f "$ENV_FILE" ]; then
  echo "env file not found: $ENV_FILE" >&2
  exit 1
fi

TESFA_DATABASE_URL="$(grep '^TESFA_DATABASE_URL=' "$ENV_FILE" | cut -d= -f2-)"
TESFA_VAULT_MASTER_KEY="$(grep '^TESFA_VAULT_MASTER_KEY=' "$ENV_FILE" | cut -d= -f2-)"
TESFA_VAULT_KEY_VERSION="$(grep '^TESFA_VAULT_KEY_VERSION=' "$ENV_FILE" | cut -d= -f2-)"

if [ -z "$TESFA_DATABASE_URL" ] || [ -z "$TESFA_VAULT_MASTER_KEY" ] || [ -z "$TESFA_VAULT_KEY_VERSION" ]; then
  echo "required Tesfa vault env vars are missing from $ENV_FILE" >&2
  exit 1
fi

export TESFA_DATABASE_URL
export TESFA_VAULT_MASTER_KEY
export TESFA_VAULT_KEY_VERSION

TOKEN_JSON="$("$VENV_PY" "$VAULT_HELPER" get_token "$TELEGRAM_USER_ID" x)"
X_TOKEN="$(printf '%s' "$TOKEN_JSON" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('token',''))")"

if [ -z "$X_TOKEN" ]; then
  echo "no active x token found for telegram_user_id=$TELEGRAM_USER_ID" >&2
  exit 1
fi

PAYLOAD="$(python3 - <<PY2
import json
print(json.dumps({"text": """$TEXT"""}))
PY2
)"

TMP_RESP="$(mktemp)"
HTTP_CODE="$(curl -sS -o "$TMP_RESP" -w "%{http_code}" -X POST \
  -H "Authorization: Bearer $X_TOKEN" \
  -H "Content-Type: application/json" \
  https://api.x.com/2/tweets \
  -d "$PAYLOAD")"

RESP="$(cat "$TMP_RESP")"
rm -f "$TMP_RESP"

if [ "$HTTP_CODE" -lt 200 ] || [ "$HTTP_CODE" -ge 300 ]; then
  echo "x posting request failed with HTTP $HTTP_CODE" >&2
  echo "$RESP" >&2
  exit 1
fi

python3 - <<PY3
import json
resp = json.loads('''$RESP''')
data = resp.get("data", {})
print(json.dumps({
  "status": "ok",
  "post_id": data.get("id"),
  "text": data.get("text")
}, indent=2))
PY3
