"""Run with python -m examples.fx_review from the extracted release."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from chefcore.gate import Gate
from examples.evaluate import BUGGY, FIXED, fixture


def demo(root):
    fixture(root, BUGGY)
    gate = Gate(root)
    task = "synthetic-fees"
    files = ["ledger.py", "fx_check.py"]
    commands = {case: [sys.executable, "-B", "fx_check.py", case]
                for case in ("precision", "loss")}
    gate.plan(task, files, commands, ["risk"])
    for name in commands:
        gate.test(task, name, authorized=True)
    gate.finding(task, "fee-loss", "critical", "Synthetic loss is clamped to zero")
    before = gate.verify(task)
    recovered = Gate(root).verify(task)
    fixture(root, FIXED)
    gate.finding(task, "fee-loss", "critical", "Signed decimal difference restored", resolved=True)
    stale = gate.verify(task)
    for name in commands:
        gate.test(task, name, authorized=True)
    return dict(initial=before, reopened=recovered, after_edit=stale,
                after_checks=gate.verify(task), events=gate.history(task))


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        print(json.dumps(demo(Path(directory)), indent=2, default=str))
