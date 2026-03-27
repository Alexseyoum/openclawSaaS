#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path

ROLES_PATH = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/config/roles.json")

ADMIN_PATTERNS = [
    r"\bupdate\b.*\bprompt\b",
    r"\bchange\b.*\bprompt\b",
    r"\bmodify\b.*\bprompt\b",
    r"\bedit\b.*\bprompt\b",
    r"\bprompt rules?\b",
    r"\bsystem rules?\b",
    r"\bupdate\b.*\bagent\b.*\brules?\b",
    r"\bchange\b.*\bsystem\b",
    r"\bmodify\b.*\bsystem\b",
    r"\bmanage users?\b",
    r"\badd user\b",
    r"\bremove user\b",
    r"\ballowlist\b",
    r"\bchange\b.*\bbot behavior\b",
    r"\bedit\b.*\bAGENTS\.md\b",
    r"\bedit\b.*\bsystem\.txt\b",
    r"\bedit\b.*\bSOUL\.md\b",
    r"\bedit\b.*\bIDENTITY\.md\b",
]

DENY_REPLY = (
    "I can’t help with prompt, system, or user-management changes from your user role. "
    "I can still help you build, ship, deploy, test, create reminders, and plan launch."
)

def load_role(telegram_user_id: str) -> str:
    if not ROLES_PATH.exists():
        return "user"
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    return roles.get(telegram_user_id, "user")

def is_admin_intent(message_text: str) -> bool:
    text = message_text.lower()
    return any(re.search(pattern, text) for pattern in ADMIN_PATTERNS)

def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: admin_intent_guard.py <telegram_user_id> <message_text>")

    telegram_user_id = sys.argv[1]
    message_text = sys.argv[2]
    role = load_role(telegram_user_id)

    if role != "admin" and is_admin_intent(message_text):
        print(json.dumps({
            "allowed": False,
            "role": role,
            "reason": "admin_only_intent",
            "reply": DENY_REPLY
        }, indent=2))
        return

    print(json.dumps({
        "allowed": True,
        "role": role
    }, indent=2))

if __name__ == "__main__":
    main()
