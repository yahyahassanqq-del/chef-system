"""Durable, at-most-once dispatch for operator-authorized local workflows."""
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .gate import linked


class Checkpoints:
    def __init__(self, directory):
        directory = Path(directory)
        if linked(directory):
            raise ValueError("Unsafe checkpoint directory")
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "dispatch.sqlite3"
        for file in [self.path, *directory.glob("dispatch.sqlite3-*")]:
            if linked(file) or (file.exists() and file.stat().st_nlink != 1):
                raise ValueError("Unsafe checkpoint database")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS steps (name TEXT PRIMARY KEY, binding TEXT NOT NULL, result TEXT)")

    def once(self, name, request, operation):
        binding = hashlib.sha256(json.dumps(request, sort_keys=True, allow_nan=False).encode()).hexdigest()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT binding,result FROM steps WHERE name=?", (name,)).fetchone()
            if row:
                if row[0] != binding:
                    raise ValueError(f"Changed request for completed or pending step {name}")
                if row[1] is None:
                    raise ValueError(f"Step {name} has an uncertain outcome; automatic retry withheld")
                return json.loads(row[1])
            db.execute("INSERT INTO steps VALUES (?,?,NULL)", (name, binding))
        value = operation()
        encoded = json.dumps(value, sort_keys=True, allow_nan=False)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE steps SET result=? WHERE name=? AND binding=? AND result IS NULL",
                       (encoded, name, binding))
        return json.loads(encoded)
