"""Tamper-evident audit log for AI agent tool calls, stored in SQLite.

Each event stores the hash of the previous event, so changing or removing
an old row breaks the chain and verify_chain() will catch it.
"""
import hashlib
import json
import sqlite3
import time

from detectors import find_injection, redact

GENESIS_HASH = "0" * 64

SCHEMA = """
CREATE TABLE IF NOT EXISTS policies (
    agent   TEXT NOT NULL,
    tool    TEXT NOT NULL,
    allowed INTEGER NOT NULL,
    PRIMARY KEY (agent, tool)
);
CREATE TABLE IF NOT EXISTS events (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    ts        REAL NOT NULL,
    agent     TEXT NOT NULL,
    tool      TEXT NOT NULL,
    args      TEXT NOT NULL,
    output    TEXT NOT NULL,
    decision  TEXT NOT NULL,      -- 'allowed' or 'denied'
    flags     TEXT NOT NULL,      -- JSON list of things we detected
    prev_hash TEXT NOT NULL,
    hash      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_agent_ts ON events (agent, ts);
CREATE INDEX IF NOT EXISTS idx_events_decision ON events (decision);
"""


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def set_policy(conn, agent, tool, allowed):
    conn.execute(
        "INSERT OR REPLACE INTO policies (agent, tool, allowed) VALUES (?, ?, ?)",
        (agent, tool, int(allowed)),
    )
    conn.commit()


def _compute_hash(prev_hash, ts, agent, tool, args, output, decision, flags):
    payload = json.dumps(
        [prev_hash, ts, agent, tool, args, output, decision, flags], sort_keys=True
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def log_event(conn, agent, tool, args, output="", ts=None):
    """Check policy + detectors, redact secrets, and append a chained row."""
    ts = ts if ts is not None else time.time()

    # Default deny: no policy row means the tool is not allowed.
    row = conn.execute(
        "SELECT allowed FROM policies WHERE agent = ? AND tool = ?", (agent, tool)
    ).fetchone()
    decision = "allowed" if row and row["allowed"] else "denied"

    flags = []
    if find_injection(args) or find_injection(output):
        flags.append("prompt_injection")

    # Redact BEFORE storing, so secrets never reach the database.
    args, found_args = redact(args)
    output, found_out = redact(output)
    flags += [f"sensitive:{name}" for name in sorted(set(found_args + found_out))]
    flags_json = json.dumps(flags)

    # BEGIN IMMEDIATE locks the DB so two writers can't read the same last hash.
    conn.execute("BEGIN IMMEDIATE")
    try:
        last = conn.execute("SELECT hash FROM events ORDER BY id DESC LIMIT 1").fetchone()
        prev_hash = last["hash"] if last else GENESIS_HASH
        new_hash = _compute_hash(prev_hash, ts, agent, tool, args, output, decision, flags_json)
        conn.execute(
            "INSERT INTO events (ts, agent, tool, args, output, decision, flags, prev_hash, hash) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (ts, agent, tool, args, output, decision, flags_json, prev_hash, new_hash),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return decision, flags


def verify_chain(conn):
    """Recompute every hash. Returns (True, None) or (False, id_of_first_bad_row)."""
    expected_prev = GENESIS_HASH
    for r in conn.execute("SELECT * FROM events ORDER BY id"):
        if r["prev_hash"] != expected_prev:
            return False, r["id"]
        recomputed = _compute_hash(
            r["prev_hash"], r["ts"], r["agent"], r["tool"],
            r["args"], r["output"], r["decision"], r["flags"],
        )
        if recomputed != r["hash"]:
            return False, r["id"]
        expected_prev = r["hash"]
    return True, None


# ---- simple queries ----

def denied_by_agent(conn, agent):
    return conn.execute(
        "SELECT id, tool, args FROM events WHERE agent = ? AND decision = 'denied' ORDER BY id",
        (agent,),
    ).fetchall()


def flagged_events(conn):
    return conn.execute(
        "SELECT id, agent, tool, flags FROM events WHERE flags != '[]' ORDER BY id"
    ).fetchall()


def event_counts_per_agent(conn):
    return conn.execute(
        "SELECT agent, COUNT(*) AS total, "
        "SUM(decision = 'denied') AS denied FROM events GROUP BY agent"
    ).fetchall()
