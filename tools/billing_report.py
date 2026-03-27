#!/usr/bin/env python3
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

DB = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/data/billing/usage.sqlite")

def current_period():
    return datetime.now(timezone.utc).strftime("%Y-%m")

def connect():
    return sqlite3.connect(DB)

def summary(period: str):
    conn = connect()
    cur = conn.cursor()

    print(f"billing summary for {period}")
    print()

    print("usage by user:")
    rows = list(cur.execute("""
        SELECT user_id, plan, request_count, input_tokens, output_tokens, estimated_cost_usd
        FROM monthly_usage_by_user
        WHERE period = ?
        ORDER BY estimated_cost_usd DESC, request_count DESC, user_id
    """, (period,)))
    if not rows:
        print("  no rows")
    else:
        for row in rows:
            user_id, plan, request_count, input_tokens, output_tokens, cost = row
            print(f"  user={user_id} plan={plan or '-'} requests={request_count} input={input_tokens} output={output_tokens} cost_usd={cost:.6f}")

    print()
    print("usage by event type:")
    rows = list(cur.execute("""
        SELECT artifact_type, COUNT(*) AS events
        FROM usage_events
        WHERE substr(ts, 1, 7) = ?
        GROUP BY artifact_type
        ORDER BY events DESC, artifact_type
    """, (period,)))
    if not rows:
        print("  no rows")
    else:
        for artifact_type, events in rows:
            print(f"  artifact_type={artifact_type or '-'} events={events}")

    print()
    print("recent system errors:")
    rows = list(cur.execute("""
        SELECT id, ts, user_id, artifact_type, notes
        FROM usage_events
        WHERE status = 'system_error'
        ORDER BY id DESC
        LIMIT 10
    """))
    if not rows:
        print("  none")
    else:
        for row in rows:
            print(f"  id={row[0]} ts={row[1]} user={row[2]} artifact={row[3]} notes={row[4]}")

    conn.close()

def user_report(user_id: str):
    conn = connect()
    cur = conn.cursor()

    print(f"billing report for user {user_id}")
    print()

    print("recent usage:")
    rows = list(cur.execute("""
        SELECT id, ts, plan, artifact_type, status, input_tokens, output_tokens, estimated_cost_usd, notes
        FROM usage_events
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 20
    """, (user_id,)))
    if not rows:
        print("  no rows")
    else:
        for row in rows:
            print(
                f"  id={row[0]} ts={row[1]} plan={row[2] or '-'} "
                f"artifact={row[3] or '-'} status={row[4]} "
                f"input={row[5]} output={row[6]} cost_usd={row[7]:.6f} notes={row[8]}"
            )

    print()
    print("monthly totals:")
    rows = list(cur.execute("""
        SELECT period, channel, plan, request_count, input_tokens, output_tokens, estimated_cost_usd
        FROM monthly_usage_by_user
        WHERE user_id = ?
        ORDER BY period DESC
    """, (user_id,)))
    if not rows:
        print("  no rows")
    else:
        for row in rows:
            print(
                f"  period={row[0]} channel={row[1]} plan={row[2] or '-'} "
                f"requests={row[3]} input={row[4]} output={row[5]} cost_usd={row[6]:.6f}"
            )

    conn.close()

def main():
    if len(sys.argv) < 2:
        print("usage:")
        print("  billing_report.py summary [YYYY-MM]")
        print("  billing_report.py user <telegram_user_id>")
        raise SystemExit(1)

    mode = sys.argv[1].strip().lower()

    if mode == "summary":
        period = sys.argv[2].strip() if len(sys.argv) >= 3 else current_period()
        summary(period)
        return

    if mode == "user":
        if len(sys.argv) < 3:
            print("missing user id")
            raise SystemExit(1)
        user_report(sys.argv[2].strip())
        return

    print(f"unknown mode: {mode}")
    raise SystemExit(1)

if __name__ == "__main__":
    main()
