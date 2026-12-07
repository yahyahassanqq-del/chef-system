"""Executable oracle for the synthetic research-ledger fixture."""
import os
import sys
from decimal import Decimal

from ledger import net


def check(case):
    if os.environ.get("FFX_NO_BROKER_ORDERS") != "1":
        raise RuntimeError("research-only policy missing")
    cases = {
        "smoke": ("1.00", "0", "1.00"),
        "precision": ("0.30", "0.20", "0.10"),
        "loss": ("0.10", "0.30", "-0.20"),
    }
    gross, fee, expected = cases[case]
    actual = net(gross, fee)
    print(f"{case}: expected={expected} actual={actual}")
    return Decimal(str(actual)) == Decimal(expected)


if __name__ == "__main__":
    sys.exit(0 if check(sys.argv[1]) else 1)
