#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

INSTANCE_ROOT = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor")
WORKSPACE = INSTANCE_ROOT / "workspace"
ROLES_PATH = WORKSPACE / "config" / "roles.json"
REGISTRY_PATH = WORKSPACE / "config" / "user_registry.json"
CONFIG_PATH = INSTANCE_ROOT / "openclaw.json"

VALID_ROLES = {"admin", "user"}

def load_json(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))

def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

def ensure_allow_from(user_id: str):
    cfg = load_json(CONFIG_PATH, {})
    telegram = cfg.setdefault("channels", {}).setdefault("telegram", {})
    allow = telegram.setdefault("allowFrom", [])
    allow_str = [str(x) for x in allow]
    if user_id not in allow_str:
        allow.append(user_id)
    save_json(CONFIG_PATH, cfg)

def remove_allow_from(user_id: str):
    cfg = load_json(CONFIG_PATH, {})
    telegram = cfg.setdefault("channels", {}).setdefault("telegram", {})
    allow = telegram.setdefault("allowFrom", [])
    telegram["allowFrom"] = [x for x in allow if str(x) != user_id]
    save_json(CONFIG_PATH, cfg)

def cmd_set(args):
    if args.role not in VALID_ROLES:
        raise SystemExit(f"invalid role: {args.role}")

    user_id = str(args.telegram_id)

    roles = load_json(ROLES_PATH, {})
    roles[user_id] = args.role
    save_json(ROLES_PATH, roles)

    registry = load_json(REGISTRY_PATH, {})
    registry[user_id] = {
        "role": args.role,
        "username": args.username or "",
        "first": args.first or "",
        "lang": args.lang or "",
        "registered": args.registered or "",
    }
    save_json(REGISTRY_PATH, registry)

    ensure_allow_from(user_id)

    print(json.dumps({
        "ok": True,
        "action": "set",
        "telegram_id": user_id,
        "role": args.role,
        "telegram_allow_from_updated": True
    }, indent=2))

def cmd_remove(args):
    user_id = str(args.telegram_id)

    roles = load_json(ROLES_PATH, {})
    roles.pop(user_id, None)
    save_json(ROLES_PATH, roles)

    registry = load_json(REGISTRY_PATH, {})
    registry.pop(user_id, None)
    save_json(REGISTRY_PATH, registry)

    remove_allow_from(user_id)

    print(json.dumps({
        "ok": True,
        "action": "remove",
        "telegram_id": user_id,
        "telegram_allow_from_updated": True
    }, indent=2))

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_set = sub.add_parser("set")
    p_set.add_argument("--telegram-id", required=True)
    p_set.add_argument("--role", required=True)
    p_set.add_argument("--username")
    p_set.add_argument("--first")
    p_set.add_argument("--lang")
    p_set.add_argument("--registered")
    p_set.set_defaults(func=cmd_set)

    p_remove = sub.add_parser("remove")
    p_remove.add_argument("--telegram-id", required=True)
    p_remove.set_defaults(func=cmd_remove)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
