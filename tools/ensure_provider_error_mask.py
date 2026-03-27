#!/usr/bin/env python3
from pathlib import Path
import shutil
import time

DIST_DIR = Path("/usr/lib/node_modules/openclaw/dist")
GENERIC = "We're having a temporary service issue. Please try again shortly."

TARGET_SUBSTRINGS = [
    "returned a billing error",
    "run out of credits",
    "insufficient balance",
    "billing dashboard and top up or switch to a different API key"
]

def should_replace_line(line: str) -> bool:
    lowered = line.lower()
    return (
        "billing error" in lowered and
        ("run out of credits" in lowered or "insufficient balance" in lowered)
    )

def patch_text(text: str) -> tuple[str, bool]:
    changed = False
    lines = text.splitlines(keepends=True)
    out = []

    for line in lines:
        if should_replace_line(line):
            indent = line[:len(line) - len(line.lstrip())]
            newline = "\n" if line.endswith("\n") else ""
            out.append(f'{indent}return "{GENERIC}";{newline}')
            changed = True
        else:
            out.append(line)

    return "".join(out), changed

def main():
    results = []
    for path in sorted(DIST_DIR.rglob("*.js")):
        try:
            text = path.read_text(encoding="utf-8")
        except Exception as e:
            results.append((str(path), f"fail:read:{e}"))
            continue

        if not all(token in text for token in ["billing error", "insufficient balance"]):
            continue

        patched, changed = patch_text(text)
        if not changed:
            results.append((str(path), "skip:not-matched"))
            continue

        backup = path.with_name(path.name + ".bak." + time.strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(path, backup)
        path.write_text(patched, encoding="utf-8")
        results.append((str(path), f"ok:patched:{backup.name}"))

    print("provider error mask patch results:")
    for name, result in results:
        print(f"{name} :: {result}")

if __name__ == "__main__":
    main()
