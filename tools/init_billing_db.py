#!/usr/bin/env python3
import sqlite3
from pathlib import Path

db_path = Path("/home/sysadmin/openclaw-instances/tesfa-dashboard-investor/workspace/data/billing/usage.sqlite")
db_path.parent.mkdir(parents=True, exist_ok=True)

conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS usage_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    user_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    plan TEXT,
    artifact_type TEXT,
    request_count INTEGER NOT NULL DEFAULT 1,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    estimated_cost_usd REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    notes TEXT
)
""")

cur.execute("""
CREATE INDEX IF NOT EXISTS idx_usage_events_user_ts
ON usage_events(user_id, ts)
""")

cur.execute("""
CREATE INDEX IF NOT EXISTS idx_usage_events_status_ts
ON usage_events(status, ts)
""")

cur.execute("""
CREATE VIEW IF NOT EXISTS monthly_usage_by_user AS
SELECT
    substr(ts, 1, 7) AS period,
    user_id,
    channel,
    COALESCE(plan, '') AS plan,
    COUNT(*) AS event_count,
    SUM(request_count) AS request_count,
    SUM(input_tokens) AS input_tokens,
    SUM(output_tokens) AS output_tokens,
    SUM(estimated_cost_usd) AS estimated_cost_usd
FROM usage_events
GROUP BY substr(ts, 1, 7), user_id, channel, COALESCE(plan, '')
""")

conn.commit()
conn.close()

print(f"initialized {db_path}")
