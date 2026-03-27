#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 5 ]; then
  echo "usage: vercel_deploy.sh <telegram_user_id> <project_name> <repo_owner> <repo_name> <framework> [prod|preview]" >&2
  exit 1
fi

TELEGRAM_USER_ID="$1"
PROJECT_NAME="$2"
REPO_OWNER="$3"
REPO_NAME="$4"
FRAMEWORK="$5"
TARGET="${6:-prod}"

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

TOKEN_JSON="$("$VENV_PY" "$VAULT_HELPER" get_token "$TELEGRAM_USER_ID" vercel)"
VERCEL_TOKEN="$(printf '%s' "$TOKEN_JSON" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('token',''))")"

if [ -z "$VERCEL_TOKEN" ]; then
  echo "no active vercel token found for telegram_user_id=$TELEGRAM_USER_ID" >&2
  exit 1
fi

AUTH_JSON="$(curl -fsSL -H "Authorization: Bearer $VERCEL_TOKEN" https://api.vercel.com/v2/user)"
VERCEL_USER_ID="$(printf '%s' "$AUTH_JSON" | python3 -c "import sys, json; print(json.load(sys.stdin).get('user',{}).get('id',''))")"
VERCEL_USERNAME="$(printf '%s' "$AUTH_JSON" | python3 -c "import sys, json; u=json.load(sys.stdin).get('user',{}); print(u.get('username') or u.get('email',''))")"

if [ -z "$VERCEL_USER_ID" ]; then
  echo "vercel token validation failed" >&2
  exit 1
fi

if [ "$TARGET" = "prod" ]; then
  DEPLOY_TARGET="production"
else
  DEPLOY_TARGET="preview"
fi

DEPLOY_PAYLOAD="$(python3 - <<PY2
import json
print(json.dumps({
  "name": "$PROJECT_NAME",
  "target": "$DEPLOY_TARGET",
  "gitSource": {
    "type": "github",
    "repo": "$REPO_NAME",
    "org": "$REPO_OWNER",
    "ref": "main"
  },
  "projectSettings": {
    "framework": "$FRAMEWORK"
  }
}))
PY2
)"

TMP_RESP="$(mktemp)"
HTTP_CODE="$(curl -sS -o "$TMP_RESP" -w "%{http_code}" -X POST \
  -H "Authorization: Bearer $VERCEL_TOKEN" \
  -H "Content-Type: application/json" \
  https://api.vercel.com/v13/deployments \
  -d "$DEPLOY_PAYLOAD")"

DEPLOY_RESP="$(cat "$TMP_RESP")"
rm -f "$TMP_RESP"

if [ "$HTTP_CODE" -lt 200 ] || [ "$HTTP_CODE" -ge 300 ]; then
  echo "vercel deployment request failed with HTTP $HTTP_CODE" >&2
  echo "$DEPLOY_RESP" >&2
  exit 1
fi

DEPLOYMENT_ID="$(printf '%s' "$DEPLOY_RESP" | python3 -c "import sys, json; print(json.load(sys.stdin).get('id',''))")"
DEPLOYMENT_URL="$(printf '%s' "$DEPLOY_RESP" | python3 -c "import sys, json; print(json.load(sys.stdin).get('url',''))")"
DEPLOYMENT_INSPECT_URL="$(printf '%s' "$DEPLOY_RESP" | python3 -c "import sys, json; print(json.load(sys.stdin).get('inspectorUrl',''))")"

python3 - <<PY3
import json
url = "$DEPLOYMENT_URL"
if url and not url.startswith("http"):
    url = "https://" + url
print(json.dumps({
  "status": "ok",
  "project_name": "$PROJECT_NAME",
  "deployment_id": "$DEPLOYMENT_ID",
  "deployment_url": url,
  "inspect_url": "$DEPLOYMENT_INSPECT_URL",
  "vercel_user": "$VERCEL_USERNAME",
  "target": "$DEPLOY_TARGET",
  "framework": "$FRAMEWORK",
  "repo_owner": "$REPO_OWNER",
  "repo_name": "$REPO_NAME"
}, indent=2))
PY3
