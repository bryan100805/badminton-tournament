"""Simple durable storage: SQLite locally, private Google Sheet on Cloud."""

import json
import sqlite3
import threading
from pathlib import Path
from tournament import new_state

LOCK = threading.RLock()


class ConflictError(Exception):
    pass


class Store:
    def __init__(self, sheet=None, db_path="data/tournament.db"):
        self.sheet = sheet
        self.path = Path(db_path)
        if sheet is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(self.path) as con:
                con.execute(
                    "CREATE TABLE IF NOT EXISTS tournament (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)"
                )
                con.execute(
                    "INSERT OR IGNORE INTO tournament VALUES (1, ?)",
                    (json.dumps(new_state()),),
                )

    def load(self):
        if self.sheet is not None:
            raw = self.sheet.acell("A1").value
            return json.loads(raw) if raw else new_state()
        with sqlite3.connect(self.path) as con:
            return json.loads(
                con.execute("SELECT payload FROM tournament WHERE id=1").fetchone()[0]
            )

    def mutate(self, expected_version, operation):
        """Reject stale writes; serialize writes within the single app process."""
        with LOCK:
            if self.sheet is not None:
                s = self.load()
                if s["version"] != expected_version:
                    raise ConflictError("Tournament changed. Refresh and try again.")
                operation(s)
                s["version"] += 1
                payload = json.dumps(s, ensure_ascii=False, separators=(",", ":"))
                if len(payload) > 48000:
                    raise ValueError(
                        "Tournament exceeds the Google Sheets single-cell storage limit."
                    )
                self.sheet.update_acell("A1", payload)
                return s
            with sqlite3.connect(self.path) as con:
                con.execute("BEGIN IMMEDIATE")
                s = json.loads(
                    con.execute("SELECT payload FROM tournament WHERE id=1").fetchone()[
                        0
                    ]
                )
                if s["version"] != expected_version:
                    raise ConflictError("Tournament changed. Refresh and try again.")
                operation(s)
                s["version"] += 1
                con.execute(
                    "UPDATE tournament SET payload=? WHERE id=1", (json.dumps(s),)
                )
                return s
