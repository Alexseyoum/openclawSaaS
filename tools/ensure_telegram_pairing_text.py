#!/usr/bin/env python3
from pathlib import Path
import shutil
import time

DIST_DIR = Path("/usr/lib/node_modules/openclaw/dist")

OLD = "OpenClaw: access not configured."
NEW = "Access not configured."

def main():
    results = []
    for path in sorted(DIST_DIR.rglob("*.js")):
        try:
            text = path.read_text(encoding="utf-8")
        except Exception as e:
            results.append((path.name, f"fail:read:{e}"))
            continue

        if OLD not in text:
            results.append((path.name, "skip:not-found"))
            continue

        updated = text.replace(OLD, NEW)
        if updated == text:
            results.append((path.name, "ok:already-patched"))
            continue

        backup = path.with_name(path.name + ".bak." + time.strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, backup)
        path.write_text(updated, encoding="utf-8")
        results.append((path.name, f"ok:patched:{backup.name}"))

    print("telegram pairing text patch results:")
    for name, result in results:
        print(f"{name} :: {result}")

if __name__ == "__main__":
    main()
