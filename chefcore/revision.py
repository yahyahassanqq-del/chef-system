"""Optional read-only Git provenance for files already selected by the operator."""
import hashlib
import os
import shutil
import subprocess

from .gate import Gate, project_file


def capture(args):
    gate = Gate(args.root)
    plan = gate._plan(args.task)
    binary = shutil.which("git")
    if not binary:
        raise ValueError("Git is unavailable")
    env = {k: v for k, v in os.environ.items()
           if k.upper() in {"SYSTEMROOT", "PATH", "WINDIR", "TEMP", "TMP"}}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")

    def git(*argv):
        result = subprocess.run([binary, "--no-pager", "-C", str(gate.root),
                                 "--literal-pathspecs", *argv], env=env,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
        if result.returncode:
            raise ValueError("Git could not inspect the selected committed repository")
        return result.stdout

    head = git("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    algorithm = git("rev-parse", "--show-object-format").decode().strip()
    if algorithm not in {"sha1", "sha256"}:
        raise ValueError("Unsupported Git object format")
    files = {}
    for name in plan["files"]:
        path = project_file(gate.root, name)
        raw = git("ls-tree", "-z", head, "--", name)
        committed = raw.split(b"\t", 1)[0].split()[-1].decode() if raw else None
        h = hashlib.new(algorithm)
        h.update(f"blob {path.stat().st_size}\0".encode())
        content = hashlib.sha256()
        with path.open("rb") as f:
            for block in iter(lambda: f.read(131072), b""):
                h.update(block)
                content.update(block)
        files[name] = {"sha256": content.hexdigest(), "committed_blob": committed,
                       "working_bytes_differ_from_commit": h.hexdigest() != committed}
    return gate.record(args.task, "git_snapshot", {"commit": head, "files": files})


def register(subparsers):
    command = subparsers.add_parser("revision", help="Record committed and working file identities")
    command.add_argument("task")
    command.set_defaults(func=capture)
