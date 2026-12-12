import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "agentforge.db"

def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS research_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT NOT NULL,
            plan_json TEXT NOT NULL,
            research_json TEXT NOT NULL,
            sources_json TEXT NOT NULL,
            report TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """)

def save_research(query, plan, research, sources, report):
    with _connect() as conn:
        cursor = conn.execute(
            """INSERT INTO research_sessions
            (query, plan_json, research_json, sources_json, report, created_at)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (query, json.dumps(plan), json.dumps(research), json.dumps(sources), report,
             datetime.now(timezone.utc).isoformat(timespec="seconds"))
        )
        return cursor.lastrowid

def list_research():
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, query, created_at FROM research_sessions ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]

def get_research(research_id):
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM research_sessions WHERE id = ?", (research_id,)
        ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["plan"] = json.loads(item.pop("plan_json"))
        item["research"] = json.loads(item.pop("research_json"))
        item["sources"] = json.loads(item.pop("sources_json"))
        return item
