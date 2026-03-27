#!/usr/bin/env python3
import json
import sys
from pathlib import Path

CONFIG = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/config/billing_event_types.json")

def main():
    if len(sys.argv) < 2:
        print("missing event type", file=sys.stderr)
        raise SystemExit(1)

    event_type = sys.argv[1].strip()
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    allowed = set((cfg.get("event_types") or []))

    if event_type not in allowed:
        print(f"invalid event type: {event_type}", file=sys.stderr)
        print("allowed:", ", ".join(sorted(allowed)), file=sys.stderr)
        raise SystemExit(2)

    print(event_type)

if __name__ == "__main__":
    main()
