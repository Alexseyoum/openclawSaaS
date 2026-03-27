#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROLES_PATH = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/config/roles.json")

def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: resolve_user_context.py <telegram_user_id>")

    telegram_user_id = sys.argv[1]

    if not ROLES_PATH.exists():
        raise SystemExit(f"roles file not found: {ROLES_PATH}")

    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    role = roles.get(telegram_user_id, "user")

    print(json.dumps({
        "telegram_user_id": telegram_user_id,
        "role": role
    }, indent=2))

if __name__ == "__main__":
    main()
