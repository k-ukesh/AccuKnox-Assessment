# agent-audit-log

A small tamper-evident audit log for AI agent tool calls, built on SQLite.

When an AI agent calls tools (search, email, file access), you want a record that
an attacker or a buggy agent can't quietly rewrite. This project stores each call
in a hash chain, checks it against a per-agent policy, flags prompt-injection
attempts, and redacts secrets before they are saved.

## Features
- **Hash-chained events**: every row stores the previous row's hash; `verify_chain()` finds edits or deletions.
- **Policy table**: per-agent, per-tool allow/deny. Default is deny.
- **Detection**: regex checks for prompt-injection phrases.
- **Redaction**: API keys, emails, Aadhaar-style numbers, passwords are replaced before storage.
- **Queries**: denied calls per agent, flagged events, counts per agent (indexed).

## Run
    python demo.py
    pip install pytest && pytest

## Known limitations
- Deleting the *last* row can't be detected by the chain alone; you'd need to
  store the latest hash somewhere the attacker can't reach.
- Regex detection is easy to evade (paraphrasing, other languages). This is a baseline, not a full defence.
- SQLite is single-writer; a larger system would need Postgres and signed checkpoints.
