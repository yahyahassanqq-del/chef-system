"""Transactional cooperative scheduler. File claims are project-relative."""
import argparse
import json
import re
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path, PureWindowsPath


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", value):
        raise ValueError("Invalid identifier")
    return value


def scope(root, name):
    win = PureWindowsPath(name)
    parts = name.replace(chr(92), "/").split("/")
    if win.anchor or any(p in ("", ".", "..") or ":" in p or p.rstrip(". ") != p
                         or PureWindowsPath(p).is_reserved() or p.lower() in (".chef", ".git")
                         for p in parts):
        raise ValueError("Unsafe ownership path")
    path = root
    for part in parts:
        path = path / part
        if path.is_symlink() or (hasattr(os.path, "isjunction") and os.path.isjunction(path)):
            raise ValueError("Linked ownership path")
    path.resolve().relative_to(root)
    return "/".join(parts).casefold()


def overlaps(left, right):
    return left == right or left.startswith(right + "/") or right.startswith(left + "/")


def operate(root, action, task=None, *, deps=(), files=(), needs=(), skills=(),
            actor=None, priority=0, criteria="", reason="", lease=1800, now=None):
    root = Path(root).resolve(strict=True)
    folder = root / ".chef"
    database = folder / "tasks.sqlite3"
    for path in (folder, database, *(Path(str(database) + s) for s in ("-journal", "-wal", "-shm"))):
        if path.resolve() != path or path.is_symlink():
            raise ValueError("Linked scheduler storage")
    folder.mkdir(exist_ok=True)
    now = time.time() if now is None else now
    if task is not None:
        label(task)
    if actor is not None:
        label(actor)
    with closing(sqlite3.connect(database, timeout=10)) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, body TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS history(seq INTEGER PRIMARY KEY, at REAL, body TEXT)")
        conn.execute("BEGIN IMMEDIATE")
        items = {k: json.loads(v) for k, v in conn.execute("SELECT id,body FROM tasks")}

        def save(item, event):
            data = json.dumps(item, sort_keys=True)
            conn.execute("INSERT OR REPLACE INTO tasks VALUES (?,?)", (item["id"], data))
            conn.execute("INSERT INTO history(at,body) VALUES (?,?)",
                         (now, json.dumps({"event": event, "task": item})))
            items[item["id"]] = item

        if action == "history":
            return [json.loads(body) | {"at": at} for at, body in
                    conn.execute("SELECT at,body FROM history ORDER BY seq")]
        if action == "add":
            if not criteria.strip() or not task:
                raise ValueError("Task ID and acceptance criteria required")
            dependencies = sorted(set(map(label, deps)))
            if task in dependencies or set(dependencies) - items.keys():
                raise ValueError("Dependencies must already exist and precede this task")
            spec = dict(id=task, deps=dependencies, files=sorted({scope(root, f) for f in files}),
                        needs=sorted(set(map(label, needs))), priority=int(priority), criteria=criteria)
            if task in items:
                if any(items[task][k] != v for k, v in spec.items()):
                    raise ValueError("Existing task definition is immutable")
                return items[task]
            row = dict(spec, status="ready", owner=None, until=None, reason="", proposals={})
            save(row, "created")
            return row
        if action == "list":
            return sorted(items.values(), key=lambda r: (-r["priority"], r["id"]))
        if task not in items:
            raise ValueError("Unknown task")
        row = items[task]
        if action in ("propose", "claim"):
            if not actor or set(row["needs"]) - set(skills):
                raise ValueError("Actor lacks required capabilities")
            if row["status"] == "done":
                raise ValueError("Task completed")
            if action == "propose":
                proposal = {"skills": sorted(set(map(label, skills))), "reason": reason}
                if row["proposals"].get(actor) != proposal:
                    row["proposals"][actor] = proposal
                    save(row, "proposed")
                return row
            if not 1 <= lease <= 86400:
                raise ValueError("Lease must be between 1 and 86400 seconds")
            if row["status"] == "active":
                if row["owner"] == actor and row["until"] > now:
                    return row
                raise ValueError("Explicit release or expired lease recovery required")
            if any(items[d]["status"] != "done" for d in row["deps"]):
                raise ValueError("Unfinished dependencies")
            for other in items.values():
                if other["status"] == "active" and any(overlaps(a, b) for a in row["files"] for b in other["files"]):
                    raise ValueError("Conflicting file ownership: " + other["id"])
            row.update(status="active", owner=actor, until=now + lease, reason="")
        elif action == "recover":
            if row["status"] == "ready":
                return row
            if row["status"] != "active" or row["until"] > now or not reason.strip():
                raise ValueError("Recovery requires expired assignment and operator confirmation")
            row.update(status="ready", owner=None, until=None, reason=reason)
        elif action in ("release", "block", "finish"):
            state = {"release": "ready", "block": "blocked", "finish": "done"}[action]
            if row["status"] == state and row.get("last_actor") == actor and row["reason"] == reason:
                return row
            if not actor or row["owner"] != actor or row["status"] != "active" or not reason.strip():
                raise ValueError("Current owner and reason required")
            row.update(status=state, owner=None, until=None, reason=reason, last_actor=actor)
        else:
            raise ValueError("Unknown scheduler operation")
        save(row, action)
        return row


def register(subparsers):
    parser = subparsers.add_parser("task", help="Manage assignments and cooperative file claims")
    parser.add_argument("action", choices="add list propose claim release block finish recover history".split())
    parser.add_argument("task", nargs="?")
    for field in ("deps", "files", "needs", "skills"):
        parser.add_argument("--" + field, nargs="+", default=[])
    for field in ("actor", "criteria", "reason"):
        parser.add_argument("--" + field, default="")
    parser.add_argument("--priority", type=int, default=0)
    parser.add_argument("--lease", type=int, default=1800)
    parser.set_defaults(func=dispatch)


def dispatch(args):
    values = {k: getattr(args, k) for k in
              "deps files needs skills actor criteria reason priority lease".split()}
    values["actor"] = values["actor"] or None
    return operate(args.root, args.action, args.task, **values)
