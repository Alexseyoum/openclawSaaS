#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ROLES_PATH = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/config/roles.json")

def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: assert_role.py <telegram_user_id> <required_role>")

    telegram_user_id = sys.argv[1]
    required_role = sys.argv[2]

    if not ROLES_PATH.exists():
        raise SystemExit(f"roles file not found: {ROLES_PATH}")

    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    actual_role = roles.get(telegram_user_id, "user")

    allowed = actual_role == required_role or actual_role == "admin"

    print(json.dumps({
        "telegram_user_id": telegram_user_id,
        "required_role": required_role,
        "actual_role": actual_role,
        "allowed": allowed
    }, indent=2))

    if not allowed:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
