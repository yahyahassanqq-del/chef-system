"""Revision-bound local evidence. Trust the operator, host, and approved test code."""
import hashlib
import json
import os
import sqlite3
import subprocess
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def linked(path):
    return path.is_symlink() or bool(path.exists() and getattr(path.stat(), "st_file_attributes", 0) & 1024)


def project_file(root, name):
    """Only ordinary relative files; reject links, ADS, dot metadata and secret filenames."""
    if not isinstance(name, str) or not name or "\\" in name or ":" in name or PureWindowsPath(name).drive:
        raise ValueError("invalid project path")
    path = root
    for part in name.split("/"):
        if not part or part.startswith(".") or part.endswith((" ", ".")) or PureWindowsPath(part).is_reserved():
            raise ValueError("invalid project path")
        path = path / part
        if linked(path):
            raise ValueError("linked project path")
    if (path.suffix.lower() in {".pem", ".key", ".p12", ".pfx"}
            or not path.is_file() or path.stat().st_nlink != 1):
        raise ValueError("unavailable project file")
    return path


class Gate:
    def __init__(self, root, attest=None):
        self.root = Path(root).resolve(strict=True)
        self.attest = attest  # trusted host callback, never read from project config
        folder = self.root / ".chef"
        if linked(folder):
            raise ValueError("unsafe state directory")
        folder.mkdir(exist_ok=True)
        self.db = folder / "evidence.sqlite3"
        for path in (self.db, *(folder.glob("evidence.sqlite3-*"))):
            if linked(path) or (path.exists() and path.stat().st_nlink != 1):
                raise ValueError("unsafe database path")
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS events(
                    n INTEGER PRIMARY KEY, task TEXT, kind TEXT, time TEXT,
                    body TEXT, prev TEXT, hash TEXT);
                CREATE INDEX IF NOT EXISTS by_task ON events(task,n);
                CREATE TRIGGER IF NOT EXISTS immutable_update BEFORE UPDATE ON events
                    BEGIN SELECT RAISE(ABORT,'immutable'); END;
                CREATE TRIGGER IF NOT EXISTS immutable_delete BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT,'immutable'); END;
            """)

    def _connect(self):
        conn = sqlite3.connect(self.db, timeout=10)
        conn.execute("PRAGMA trusted_schema=OFF")
        return conn

    def _append(self, task, kind, data, once=False, expected_head=None):
        now = datetime.now(timezone.utc).isoformat()
        body = json.dumps(data, sort_keys=True, allow_nan=False)
        with closing(self._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            if once:
                row = conn.execute("SELECT body FROM events WHERE task=? AND kind=?", (task,kind)).fetchone()
                if row:
                    if row[0] != body:
                        raise ValueError("immutable plan conflict; use a new task id")
                    return data
            row = conn.execute("SELECT hash FROM events WHERE task=? ORDER BY n DESC LIMIT 1", (task,)).fetchone()
            prev = row[0] if row else ""
            if expected_head is not None and prev != expected_head:
                # A competing writer committed after verification read its input.
                data = dict(verdict="WITHHELD", reasons=["Evidence changed during verification; verify again"])
                body = json.dumps(data, sort_keys=True, allow_nan=False)
            values = (task,kind,now,body,prev)
            conn.execute("INSERT INTO events(task,kind,time,body,prev,hash) VALUES(?,?,?,?,?,?)", (*values,digest(values)))
        return data

    def history(self, task):
        previous = ""
        result = []
        with closing(self._connect()) as conn:
            for kind,now,body,prev,checksum in conn.execute(
                "SELECT kind,time,body,prev,hash FROM events WHERE task=? ORDER BY n", (task,)
            ):
                if prev != previous or digest((task,kind,now,body,prev)) != checksum:
                    raise ValueError("damaged evidence chain")
                previous = checksum
                result.append(dict(kind=kind,time=now,data=json.loads(body),hash=checksum))
        return result

    def record(self, task, kind, data):
        return self._append(task,"note",dict(kind=kind,data=data))

    def plan(self, task, files, commands, reviewers=(), human=False, advisory=False, authors=("coordinator",), policy_binding=None, routing=None):
        if not files or len(set(files)) != len(files) or not authors:
            raise ValueError("explicit scope and authors required")
        for name in files:
            project_file(self.root,name)
        for name,argv in commands.items():
            if not name or not isinstance(argv,list) or not argv or not all(isinstance(a,str) and a for a in argv):
                raise ValueError("expected named argv lists")
        return self._append(task,"plan",dict(files=sorted(files),commands=commands,reviewers=sorted(set(reviewers)),
                            human=human,advisory=advisory,policy_binding=policy_binding,routing=routing,authors=sorted(set(authors)|{"coordinator"})),once=True)

    def _plan(self, task):
        for event in self.history(task):
            if event["kind"] == "plan":
                return event["data"]
        raise ValueError("missing plan")

    def _snapshot(self, plan):
        hashes = {}
        for name in plan["files"]:
            sha = hashlib.sha256()
            with project_file(self.root,name).open("rb") as stream:
                for block in iter(lambda:stream.read(131072), b""):
                    sha.update(block)
            hashes[name] = sha.hexdigest()
        return hashes

    def test(self, task, name, authorized=False):
        if authorized is not True:
            raise PermissionError("operator authorization required to execute test")
        plan = self._plan(task)
        argv = plan["commands"][name]
        before = self._snapshot(plan)
        env = {k:v for k,v in os.environ.items() if k.upper() in {"PATH","SYSTEMROOT","TEMP","TMP","WINDIR","LANG"}}
        env.update(FFX_NO_BROKER_ORDERS="1",PYTHONDONTWRITEBYTECODE="1")
        with tempfile.TemporaryFile() as log:
            try:
                proc = subprocess.run(argv,cwd=self.root,env=env,stdin=subprocess.DEVNULL,
                                      stdout=log,stderr=subprocess.STDOUT,timeout=60,check=False)
                code = proc.returncode
                error = None
            except (OSError, subprocess.TimeoutExpired) as exc:
                code, error = None, type(exc).__name__
            log.seek(0)
            output = log.read(8193)
        stable = self._snapshot(plan) == before
        return self._append(task,"test",dict(name=name,argv=argv,scope=before,stable=stable,exit=code,error=error,
                           output=output[:8192].decode(errors="replace"),truncated=len(output)>8192))

    def finding(self, task, id, severity, detail, resolved=False):
        if not id or not detail or severity not in {"critical","security","financial","correctness","policy","warning"}:
            raise ValueError("invalid finding")
        previous = [e["data"] for e in self.history(task) if e["kind"] == "finding" and e["data"]["id"] == id]
        if previous and previous[-1]["severity"] != severity:
            raise ValueError("finding severity is immutable")
        scope = self._snapshot(self._plan(task)) if resolved else None
        if resolved and not previous:
            raise ValueError("cannot resolve unknown finding")
        return self._append(task,"finding",dict(id=id,severity=severity,detail=detail,resolved=resolved is True,scope=scope))

    def review(self, task, role, reviewer, decision, receipt=None):
        plan = self._plan(task)
        if role not in plan["reviewers"] or not isinstance(reviewer,str) or not reviewer or decision not in {"approve","reject"}:
            raise ValueError("invalid review")
        data = dict(task=task,role=role,reviewer=reviewer,decision=decision,scope=self._snapshot(plan))
        trusted = bool(self.attest and self.attest(dict(data,scope=data["scope"].copy()),receipt) is True)
        return self._append(task,"review",dict(data,attested=trusted,receipt=receipt))

    def authorize(self, task, authorized=False):
        if authorized is not True:
            raise PermissionError("operator authorization required")
        return self._append(task,"authorization",dict(scope=self._snapshot(self._plan(task))))

    def verify(self, task):
        try:
            plan = self._plan(task)
            scope = self._snapshot(plan)
            if plan.get("policy_binding") is not None:
                name = "chef-policy.json"
                exists = (self.root/name).exists() or (self.root/name).is_symlink()
                active = json.loads(project_file(self.root,name).read_text(encoding="utf-8-sig")) if exists else {}
                if active != plan["policy_binding"]:
                    return self._append(task,"decision",dict(verdict="BLOCKED",reasons=["Project policy changed; create a new plan"]))
            events = self.history(task)
        except (ValueError,OSError,sqlite3.Error) as exc:
            return dict(verdict="WITHHELD",reasons=[str(exc)])
        tests, test_evidence, reviews, findings, opinions = {}, {}, {}, {}, {}
        human = False
        for event in events:
            kind,data = event["kind"],event["data"]
            if kind == "finding":
                findings[data["id"]] = data
            if data.get("scope") != scope:
                continue
            if kind == "test":
                tests[data["name"]] = data
                test_evidence[data["name"]] = event["hash"]
            elif kind == "authorization":
                human = True
        for event in events:
            data = event["data"]
            if (event["kind"] != "review" or data["scope"] != scope or not data["attested"]
                    or data["reviewer"] in plan["authors"]):
                continue
            receipt = data.get("receipt")
            if (isinstance(receipt, dict) and "test_evidence" in receipt
                    and receipt["test_evidence"] != test_evidence
                    and data["decision"] == "approve"):
                continue
            reviews[data["role"]] = data
            opinions[data["role"], data["reviewer"]] = data["decision"]
        blocks = [f["detail"] for f in findings.values() if (not f["resolved"] or f.get("scope") != scope) and f["severity"] != "warning"]
        failures = [f"failed test {n}" for n,t in tests.items() if t["exit"] != 0 or not t["stable"]]
        failures += [f"rejected by {role} ({reviewer})" for (role,reviewer),decision in opinions.items()
                     if decision == "reject"]
        missing = [f"missing test {n}" for n in plan["commands"] if n not in tests]
        missing += [f"missing independent review {r}" for r in plan["reviewers"] if r not in reviews]
        if len({r["reviewer"] for r in reviews.values()}) < len(reviews):
            missing.append("distinct required reviewers")
        if not plan["commands"] and not plan["advisory"]:
            missing.append("no verification command")
        if plan["human"] and not human:
            missing.append("missing operator approval")
        verdict = ("BLOCKED" if blocks else "NOT_APPROVED" if failures else "WITHHELD" if missing
                   else "ADVISORY" if plan["advisory"] else "APPROVED")
        return self._append(task,"decision",dict(verdict=verdict,reasons=blocks+failures+missing,scope=scope),
                            expected_head=events[-1]["hash"])
