# Native specialist workflow on synthetic ForgeFlowFX arithmetic

From the extracted release folder in Windows PowerShell, run the offline behavioral tests first.

```powershell
python -B -m unittest discover -s tests -p test_workflow030.py -v
```

The tests use injectable responses and explicitly identified test-host attestation. They exercise the same receipt and gate sequence as the native driver. They produce BLOCKED for the original fee code, WITHHELD after passing tests but before independent review, and APPROVED after two distinct fixture reviews. They also check that rounding loses the sub-cent result, scoped edits invalidate prior evidence, and repeated child identifiers fail closed.

To exercise the native bridge, supply an absolute path to the actual installed `codex.exe` executable. For an npm install, locate it under the installed @openai/codex package or its platform-specific package. PowerShell and batch shims are unsuitable for this Python subprocess.

```powershell
$codexExe = 'C:\path\to\codex.exe'
$fixtureEvidence = Join-Path (Get-Location) ('native-fx-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $fixtureEvidence | Out-Null
python -m examples.native_fx --backend codex --executable $codexExe --workspace $fixtureEvidence --authorize-native
python .\chef.pyz --root $fixtureEvidence status synthetic-fees-native --detail
```

The same driver accepts `--backend claude --executable C:\path\to\claude.exe`. The flag `--authorize-native` authorizes model usage and disclosure of the generated synthetic fixture and its review context. The example uses an empty workspace and sets FFX_NO_BROKER_ORDERS=1 for native and test processes.

The driver asks two separate native sessions for initial proposals, then records a negotiation and a challenge with the earlier positions as context. Specialists choose among bounded implementations and claim complementary file scopes. The coordinator applies the selected implementation from the finite catalog. The quality role examines the fixed test oracle and challenges rounding and signed loss. The example covers nonnegative fixed-point input strings at up to 12 integral and 8 fractional digits, with a test at that boundary. After the actual checks pass, the driver requests review from two new sessions for the final scoped bytes. Child and parent identifiers from the implementation phase are recorded as author sessions.

Model failures, malformed replies, ownership conflicts, test failures, or missing trusted reviews can prevent approval. Use `--workspace` to retain the evidence database, even when a live attempt fails. Exit code 0 indicates approval, 2 indicates an evidence verdict other than approval, and 1 indicates an execution or validation error.

For a v0.4 run retained with --workspace, repeat the same command and append --resume. Each native dispatch is reserved in SQLite before launch. Completed results are bound to their request and reused. The gate recomputes the final verdict. Changed fixture files, a different backend or binary path, or an unfinished reserved operation require operator investigation. The driver withholds automatic replay because a crashed process may already have consumed usage or changed files. Use a new empty workspace for an explicitly requested new run and keep the interrupted one for inspection. An interruption inside the local implementation transaction likewise stops for inspection.
