#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

ROOT = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace")
ROLES_PATH = ROOT / "config" / "roles.json"
REGISTRY_PATH = ROOT / "config" / "user_registry.json"

VALID_ROLES = {"admin", "user"}

def load_json(path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))

def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

def cmd_set(args):
    if args.role not in VALID_ROLES:
        raise SystemExit(f"invalid role: {args.role}")
    roles = load_json(ROLES_PATH, {})
    roles[str(args.telegram_id)] = args.role
    save_json(ROLES_PATH, roles)

    if any([args.username, args.first, args.lang, args.registered]):
        registry = load_json(REGISTRY_PATH, {})
        registry[str(args.telegram_id)] = {
            "role": args.role,
            "username": args.username or "",
            "first": args.first or "",
            "lang": args.lang or "",
            "registered": args.registered or "",
        }
        save_json(REGISTRY_PATH, registry)

    print(json.dumps({
        "ok": True,
        "action": "set",
        "telegram_id": str(args.telegram_id),
        "role": args.role
    }))

def cmd_remove(args):
    roles = load_json(ROLES_PATH, {})
    roles.pop(str(args.telegram_id), None)
    save_json(ROLES_PATH, roles)

    registry = load_json(REGISTRY_PATH, {})
    registry.pop(str(args.telegram_id), None)
    save_json(REGISTRY_PATH, registry)

    print(json.dumps({
        "ok": True,
        "action": "remove",
        "telegram_id": str(args.telegram_id)
    }))

def cmd_get(args):
    roles = load_json(ROLES_PATH, {})
    registry = load_json(REGISTRY_PATH, {})
    print(json.dumps({
        "telegram_id": str(args.telegram_id),
        "role": roles.get(str(args.telegram_id)),
        "registry": registry.get(str(args.telegram_id))
    }, indent=2))

def cmd_list(_args):
    roles = load_json(ROLES_PATH, {})
    registry = load_json(REGISTRY_PATH, {})
    print(json.dumps({
        "roles": roles,
        "registry": registry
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

    p_get = sub.add_parser("get")
    p_get.add_argument("--telegram-id", required=True)
    p_get.set_defaults(func=cmd_get)

    p_list = sub.add_parser("list")
    p_list.set_defaults(func=cmd_list)

    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
