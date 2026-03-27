#!/usr/bin/env python3
import json
import sys
from pathlib import Path

ENTITLEMENTS = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/config/customer_entitlements.json")
PLANS = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/config/billing_plans.json")

def main():
    user_id = sys.argv[1].strip()
    ent = json.loads(ENTITLEMENTS.read_text(encoding="utf-8"))
    plans = json.loads(PLANS.read_text(encoding="utf-8"))

    user = (ent.get("users") or {}).get(user_id)
    if user and user.get("status") == "active":
        print(user.get("plan") or plans.get("defaults", {}).get("plan", "starter"))
        return

    print(plans.get("defaults", {}).get("plan", "starter"))

if __name__ == "__main__":
    main()
