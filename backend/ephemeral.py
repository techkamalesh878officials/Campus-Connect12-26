"""Per-process SQLite demo state stored outside the repository."""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import tempfile
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(tempfile.gettempdir()) / "campusconnect-ephemeral"


def _pid_running(pid: int) -> bool:
    if pid == os.getpid():
        return True
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


def cleanup_stale() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    for folder in ROOT.glob("instance-*"):
        try:
            metadata = json.loads((folder / "instance.json").read_text(encoding="utf-8"))
            if not _pid_running(int(metadata["pid"])):
                shutil.rmtree(folder, ignore_errors=True)
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            shutil.rmtree(folder, ignore_errors=True)


class EphemeralStore:
    def __init__(self):
        cleanup_stale()
        self.instance_id = str(uuid.uuid4())
        self.directory = ROOT / f"instance-{self.instance_id}"
        self.directory.mkdir(parents=True)
        (self.directory / "instance.json").write_text(
            json.dumps({"pid": os.getpid(), "instance_id": self.instance_id}), encoding="utf-8"
        )
        self.database_path = self.directory / "campusconnect.sqlite3"
        self.log_path = self.directory / "actions.jsonl"
        self._initialize()

    def connect(self):
        connection = sqlite3.connect(self.database_path, timeout=15, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 15000")
        return connection

    def _initialize(self):
        with closing(self.connect()) as db:
            db.executescript("""
                PRAGMA journal_mode = WAL;
                CREATE TABLE users(id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, role TEXT NOT NULL CHECK(role IN ('student','organizer')));
                CREATE TABLE events(id TEXT PRIMARY KEY, organizer_id TEXT NOT NULL REFERENCES users(id), title TEXT NOT NULL CHECK(length(trim(title)) > 0), capacity INTEGER NOT NULL CHECK(capacity > 0), status TEXT NOT NULL CHECK(status IN ('open','closed')));
                CREATE TABLE registrations(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE, event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE, created_at TEXT NOT NULL, UNIQUE(user_id,event_id));
                CREATE INDEX registrations_event_idx ON registrations(event_id);
            """)
            users = [
                ("10000000-0000-4000-8000-000000000001", "asha.student@example.test", "student"),
                ("10000000-0000-4000-8000-000000000002", "rahul.student@example.test", "student"),
                ("10000000-0000-4000-8000-000000000003", "priya.student@example.test", "student"),
                ("10000000-0000-4000-8000-000000000004", "sam.student@example.test", "student"),
                ("20000000-0000-4000-8000-000000000001", "organizer.one@example.test", "organizer"),
                ("20000000-0000-4000-8000-000000000002", "organizer.two@example.test", "organizer"),
            ]
            db.executemany("INSERT INTO users VALUES(?,?,?)", users)
            events = [
                ("30000000-0000-4000-8000-000000000001", users[4][0], "Midnight Buildathon", 20, "open"),
                ("30000000-0000-4000-8000-000000000002", users[4][0], "Rooftop Indie Session", 3, "open"),
                ("30000000-0000-4000-8000-000000000003", users[5][0], "Autonomous Drone Arena", 10, "open"),
                ("30000000-0000-4000-8000-000000000004", users[5][0], "Database Fundamentals", 10, "closed"),
            ]
            db.executemany("INSERT INTO events VALUES(?,?,?,?,?)", events)
            now = datetime.now(timezone.utc).isoformat()
            db.executemany("INSERT INTO registrations VALUES(?,?,?,?)", [
                (str(uuid.uuid4()), users[0][0], events[0][0], now),
                (str(uuid.uuid4()), users[1][0], events[0][0], now),
                (str(uuid.uuid4()), users[0][0], events[1][0], now),
            ])

    def users(self, role=None):
        with closing(self.connect()) as db:
            query = "SELECT id,email,role FROM users" + (" WHERE role=?" if role in ("student", "organizer") else "") + " ORDER BY email"
            return [dict(row) for row in db.execute(query, (role,) if role in ("student", "organizer") else ())]

    def events(self, limit=100, offset=0, organizer_id=None):
        with closing(self.connect()) as db:
            q = "SELECT id,organizer_id,title,capacity,status FROM events" + (" WHERE organizer_id=?" if organizer_id else "") + " ORDER BY id LIMIT ? OFFSET ?"
            args = (organizer_id, limit, offset) if organizer_id else (limit, offset)
            return [dict(row) for row in db.execute(q, args)]

    def registrations(self, event_id=None, user_id=None):
        q = "SELECT id,user_id,event_id,created_at FROM registrations WHERE 1=1"
        args = []
        if event_id: q += " AND event_id=?"; args.append(event_id)
        if user_id: q += " AND user_id=?"; args.append(user_id)
        q += " ORDER BY created_at DESC"
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute(q, args)]

    def add_event(self, organizer_id, title, capacity):
        event = {"id": str(uuid.uuid4()), "organizer_id": organizer_id, "title": title.strip(), "capacity": capacity, "status": "open"}
        with closing(self.connect()) as db: db.execute("INSERT INTO events VALUES(:id,:organizer_id,:title,:capacity,:status)", event)
        return event

    def update_event(self, event_id, organizer_id, changes):
        with closing(self.connect()) as db:
            row = db.execute("SELECT * FROM events WHERE id=? AND organizer_id=?", (event_id, organizer_id)).fetchone()
            if not row: return None, "missing"
            if "capacity" in changes and changes["capacity"] < db.execute("SELECT count(*) FROM registrations WHERE event_id=?", (event_id,)).fetchone()[0]: return None, "capacity"
            updated = dict(row); updated.update(changes)
            db.execute("UPDATE events SET title=?,capacity=?,status=? WHERE id=? AND organizer_id=?", (updated["title"],updated["capacity"],updated["status"],event_id,organizer_id))
            return updated, None

    def delete_event(self, event_id, organizer_id):
        with closing(self.connect()) as db:
            cursor = db.execute("DELETE FROM events WHERE id=? AND organizer_id=?", (event_id, organizer_id))
            return cursor.rowcount > 0

    def join(self, event_id, user_id):
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            event = db.execute("SELECT capacity,status FROM events WHERE id=?", (event_id,)).fetchone()
            student = db.execute("SELECT 1 FROM users WHERE id=? AND role='student'", (user_id,)).fetchone()
            if not event: return None, "missing-event"
            if not student: return None, "not-student"
            if event["status"] != "open": return None, "closed"
            if db.execute("SELECT 1 FROM registrations WHERE event_id=? AND user_id=?", (event_id,user_id)).fetchone(): return None, "duplicate"
            if db.execute("SELECT count(*) FROM registrations WHERE event_id=?", (event_id,)).fetchone()[0] >= event["capacity"]: return None, "full"
            record = {"id":str(uuid.uuid4()),"user_id":user_id,"event_id":event_id,"created_at":datetime.now(timezone.utc).isoformat()}
            db.execute("INSERT INTO registrations VALUES(:id,:user_id,:event_id,:created_at)",record)
            db.commit()
            return record, None

    def delete_registration(self, event_id, user_id):
        with closing(self.connect()) as db:
            cursor = db.execute("DELETE FROM registrations WHERE event_id=? AND user_id=?", (event_id,user_id))
            return cursor.rowcount > 0

    def applicants(self, event_id, organizer_id):
        with closing(self.connect()) as db:
            if not db.execute("SELECT 1 FROM events WHERE id=? AND organizer_id=?", (event_id,organizer_id)).fetchone(): return None
            rows = db.execute("SELECT r.id,r.user_id,r.event_id,r.created_at,u.email,u.role FROM registrations r JOIN users u ON u.id=r.user_id WHERE r.event_id=? ORDER BY r.created_at",(event_id,)).fetchall()
            data = [{"id":r["id"],"user_id":r["user_id"],"event_id":r["event_id"],"created_at":r["created_at"],"student":{"id":r["user_id"],"email":r["email"],"role":r["role"]}} for r in rows]
            return data

    def log(self, entry):
        with self.log_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")

    def cleanup(self):
        if self.directory.exists(): shutil.rmtree(self.directory, ignore_errors=True)
