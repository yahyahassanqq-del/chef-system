# Scheduling work

Run from the project root. Create prerequisite tasks first. Immutable dependency lists and the requirement that each dependency already exist make cycles impossible.

```powershell
chef task add parser --files src/parser.py --needs python --priority 5 --criteria "Parser fixture passes"
chef task add integration --deps parser --files src/main.py --criteria "Integration fixture passes"
chef task propose parser --actor line1 --skills python --reason "Can own parser"
chef task claim parser --actor line1 --skills python --lease 1800
chef task finish parser --actor line1 --reason "Fixture passed"
chef task list
chef task history
```

Claims serialize through SQLite BEGIN IMMEDIATE. Disjoint tasks may be claimed by separate host workers. Case-folded relative scopes include descendants. Independent tasks that share a file must run sequentially. A capability assertion helps scheduling but does not grant host privileges.

Use `release` to relinquish work, or `block` to report a blocker and relinquish it. Both require the active actor and a reason. Claim a blocked task after resolving its blocker. Use `recover` after expiry with a reason confirming the previous worker stopped. Expiry alone never releases ownership. Inspect the worktree before reassignment. Operators run and stop workers in the host; the scheduler creates no processes. Use a shared host lock or isolated worktrees if tools can write outside this cooperative protocol.

Completion records an implementer's assertion. Deterministic acceptance is a separate operation. The local SQLite journal in .chef/tasks.sqlite3 assumes a trusted workspace owner and does not authenticate actors or resist privileged database edits.
