from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from threading import Lock

from app.models import Incident


class IncidentStore:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL UNIQUE, body TEXT NOT NULL)")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def ingest(self, incident: Incident) -> tuple[Incident, bool]:
        with self._lock, self._connect() as db:
            row = db.execute("SELECT body FROM incidents WHERE fingerprint=?", (incident.fingerprint,)).fetchone()
            if row:
                existing = Incident.model_validate_json(row["body"])
                existing.occurrences += 1
                db.execute("UPDATE incidents SET body=? WHERE fingerprint=?", (existing.model_dump_json(), existing.fingerprint))
                return existing, False
            db.execute("INSERT INTO incidents(id,fingerprint,body) VALUES(?,?,?)", (incident.id, incident.fingerprint, incident.model_dump_json()))
            return incident, True

    def list(self, limit: int = 100) -> list[Incident]:
        with self._connect() as db:
            rows = db.execute("SELECT body FROM incidents ORDER BY rowid DESC LIMIT ?", (limit,)).fetchall()
        return [Incident.model_validate_json(row["body"]) for row in rows]

    def get(self, incident_id: str) -> Incident | None:
        with self._connect() as db:
            row = db.execute("SELECT body FROM incidents WHERE id=?", (incident_id,)).fetchone()
        return Incident.model_validate_json(row["body"]) if row else None

    def update_analysis(self, incident_id: str, root_cause: str, remediation: str) -> Incident | None:
        with self._lock, self._connect() as db:
            row = db.execute("SELECT body FROM incidents WHERE id=?", (incident_id,)).fetchone()
            if not row:
                return None
            item = Incident.model_validate_json(row["body"])
            item.root_cause, item.remediation = root_cause, remediation
            db.execute("UPDATE incidents SET body=? WHERE id=?", (item.model_dump_json(), incident_id))
            return item
