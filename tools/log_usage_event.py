#!/usr/bin/env python3
import argparse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/data/billing/usage.sqlite")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--channel", default="telegram")
    parser.add_argument("--plan", default="")
    parser.add_argument("--artifact-type", default="")
    parser.add_argument("--request-count", type=int, default=1)
    parser.add_argument("--input-tokens", type=int, default=0)
    parser.add_argument("--output-tokens", type=int, default=0)
    parser.add_argument("--estimated-cost-usd", type=float, default=0.0)
    parser.add_argument("--status", default="success")
    parser.add_argument("--notes", default="")
    args = parser.parse_args()

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO usage_events (
            ts, user_id, channel, plan, artifact_type, request_count,
            input_tokens, output_tokens, estimated_cost_usd, status, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(),
            str(args.user_id).strip(),
            args.channel,
            args.plan,
            args.artifact_type,
            args.request_count,
            args.input_tokens,
            args.output_tokens,
            args.estimated_cost_usd,
            args.status,
            args.notes,
        ),
    )
    conn.commit()
    row_id = cur.lastrowid
    conn.close()

    print(f"logged usage event id={row_id}")

if __name__ == "__main__":
    main()
