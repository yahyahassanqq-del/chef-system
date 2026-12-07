"""Run from the release root with python -m examples.evaluate."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


BUGGY = """def net(gross, fee):
    return max(0, float(gross) - float(fee))
"""
FIXED = """from decimal import Decimal

def net(gross, fee):
    return Decimal(gross) - Decimal(fee)
"""
CHECK = Path(__file__).with_name("fx_check.py")


def fixture(root, source):
    (root / "ledger.py").write_text(source, encoding="utf-8")
    (root / "fx_check.py").write_bytes(CHECK.read_bytes())


def evaluate():
    profiles = {
        "single baseline": ["smoke"],
        "selective precision consultation (scripted)": ["smoke", "precision"],
        "council checklist (scripted)": ["smoke", "precision", "loss"],
        "adversarial boundary checklist (scripted)": ["loss", "precision"],
    }
    results = []
    for version, source in [("seeded", BUGGY), ("corrected", FIXED)]:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fixture(root, source)
            for profile, cases in profiles.items():
                checks = []
                for case in cases:
                    command = [sys.executable, "-B", "fx_check.py", case]
                    start = perf_counter()
                    proc = subprocess.run(command, cwd=root, capture_output=True,
                        text=True, env={**os.environ, "FFX_NO_BROKER_ORDERS": "1"},
                        timeout=20)
                    checks.append(dict(command=command, exit_code=proc.returncode,
                        stdout=proc.stdout.strip(), stderr=proc.stderr.strip(),
                        seconds=round(perf_counter()-start, 5)))
                results.append(dict(version=version, profile=profile,
                    sha256=hashlib.sha256((root/"ledger.py").read_bytes()).hexdigest(),
                    checks=checks, real_model_calls=0,
                    failed_checks=sum(item["exit_code"] != 0 for item in checks)))
    return results


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
