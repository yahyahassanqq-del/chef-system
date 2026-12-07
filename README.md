# Chef System V3

Version 0.4.0 is a local engineering preview. Chef routes tasks, coordinates file ownership and records the evidence behind each acceptance decision. The core uses Python and SQLite. The default workflow runs offline. Native clients can supply exact-packet review receipts. See [the current checkpoint](CHECKPOINT.md), [advisor escalation](ESCALATION.md) and [release verification scope](RELEASE-v0.4.0.md).

For the CLI, run `python -m chefcore --help` from the repository root. See [native reviews](NATIVE.md), [Windows plugin installation](integrations/INSTALL.md) and the [synthetic native workflow](examples/native_fx.md).

## First run

Open a terminal in the repository root. With Python 3.11 or newer on PATH, run:

```powershell
python -m chefcore --help
python -B -m unittest discover -s tests -v
python -m examples.fx_review
```

On macOS and Linux use python3. For a reusable installation with pip and setuptools available, run `python -m pip install --no-deps --no-build-isolation .` inside a virtual environment. The console entry point is `chef`. The source-tree commands above need no installation.

## Review a project

From the extracted source folder, point Chef at a disposable project that already contains the listed file:

```powershell
python -m chefcore --root C:\projects\sample init
python -m chefcore --root C:\projects\sample plan check1 "Audit the fee calculation" --mode AUDIT --file fees.py
python -m chefcore --root C:\projects\sample verify check1
python -m chefcore --root C:\projects\sample status check1 --detail
```

This deliberately incomplete audit should return WITHHELD. Configure the test command when creating a plan. Plan scope is immutable. Use a new task ID when rescoping. Use `revision TASK` to record Git commit and working-file hashes when a committed repository exists. Every subcommand has --help.

## Read by task

* TASKS.md covers assignments, leases and dependencies.
* DISCUSSION.md covers provider authorization, consultation and council rounds.
* EVIDENCE.md and SECURITY.md explain revision binding, receipts and host trust.
* RESEARCH.md inventories upstream sources and design choices.
* examples/ contains the synthetic broker-disabled FX review and repeatable comparisons.
* integrations/ contains optional native client entry points.

Native handoffs need a capable host. Paid inference requires separate operator authorization. A pasted approval cannot satisfy an independent review requirement. The local mock exercises orchestration without establishing model performance.

## Roadmap

Priorities after v0.2.0 are independently verifiable native reviewer receipts, broader operating-system coverage and comparative trials on held-out engineering tasks with measured model usage.
