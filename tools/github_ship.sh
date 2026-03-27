#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 4 ]; then
  echo "usage: github_ship.sh <telegram_user_id> <repo_owner> <repo_name> <project_dir> [public|private]" >&2
  exit 1
fi

TELEGRAM_USER_ID="$1"
REPO_OWNER="$2"
REPO_NAME="$3"
PROJECT_DIR="$4"
VISIBILITY="${5:-private}"

ENV_FILE="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.env"
VENV_PY="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/.venv/bin/python"
VAULT_HELPER="/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/tools/vault_helper.py"

if [ ! -f "$ENV_FILE" ]; then
  echo "env file not found: $ENV_FILE" >&2
  exit 1
fi

if [ ! -d "$PROJECT_DIR" ]; then
  echo "project dir not found: $PROJECT_DIR" >&2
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

TOKEN_JSON="$("$VENV_PY" "$VAULT_HELPER" get_token "$TELEGRAM_USER_ID" github)"
GITHUB_TOKEN="$(printf '%s' "$TOKEN_JSON" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('token',''))")"

if [ -z "$GITHUB_TOKEN" ]; then
  echo "no active github token found for telegram_user_id=$TELEGRAM_USER_ID" >&2
  exit 1
fi

AUTH_USER_JSON="$(curl -fsSL -H "Authorization: Bearer $GITHUB_TOKEN" -H "Accept: application/vnd.github+json" https://api.github.com/user)"
AUTH_LOGIN="$(printf '%s' "$AUTH_USER_JSON" | python3 -c "import sys, json; print(json.load(sys.stdin).get('login',''))")"

if [ -z "$AUTH_LOGIN" ]; then
  echo "github token validation failed" >&2
  exit 1
fi

REPO_API="https://api.github.com/repos/$REPO_OWNER/$REPO_NAME"
if curl -fsSL -H "Authorization: Bearer $GITHUB_TOKEN" -H "Accept: application/vnd.github+json" "$REPO_API" >/dev/null 2>&1; then
  REPO_STATUS="existing"
else
  if [ "$VISIBILITY" = "public" ]; then
    PRIVATE_FLAG="False"
  else
    PRIVATE_FLAG="True"
  fi

  CREATE_PAYLOAD="$(python3 - <<PY2
import json
print(json.dumps({
  "name": "$REPO_NAME",
  "private": $PRIVATE_FLAG,
  "auto_init": False
}))
PY2
)"

  if [ "$REPO_OWNER" = "$AUTH_LOGIN" ]; then
    curl -fsSL -X POST \
      -H "Authorization: Bearer $GITHUB_TOKEN" \
      -H "Accept: application/vnd.github+json" \
      https://api.github.com/user/repos \
      -d "$CREATE_PAYLOAD" >/dev/null
  else
    curl -fsSL -X POST \
      -H "Authorization: Bearer $GITHUB_TOKEN" \
      -H "Accept: application/vnd.github+json" \
      "https://api.github.com/orgs/$REPO_OWNER/repos" \
      -d "$CREATE_PAYLOAD" >/dev/null
  fi
  REPO_STATUS="created"
fi

REMOTE_URL="https://x-access-token:$GITHUB_TOKEN@github.com/$REPO_OWNER/$REPO_NAME.git"

cd "$PROJECT_DIR"

if [ ! -d .git ]; then
  git init
fi

CURRENT_BRANCH="$(git branch --show-current || true)"
if [ -z "$CURRENT_BRANCH" ]; then
  git checkout -b main
elif [ "$CURRENT_BRANCH" != "main" ]; then
  git branch -M main
fi

if ! git remote get-url origin >/dev/null 2>&1; then
  git remote add origin "$REMOTE_URL"
else
  git remote set-url origin "$REMOTE_URL"
fi

git add .
if git diff --cached --quiet; then
  COMMIT_STATUS="no_changes"
else
  git commit -m "Tesfa initial ship"
  COMMIT_STATUS="committed"
fi

git push -u origin main

SANITIZED_REMOTE="https://github.com/$REPO_OWNER/$REPO_NAME.git"

python3 - <<PY3
import json
print(json.dumps({
  "status": "ok",
  "repo_status": "$REPO_STATUS",
  "commit_status": "$COMMIT_STATUS",
  "repo_owner": "$REPO_OWNER",
  "repo_name": "$REPO_NAME",
  "github_login": "$AUTH_LOGIN",
  "remote_url": "$SANITIZED_REMOTE",
  "branch": "main"
}, indent=2))
PY3
