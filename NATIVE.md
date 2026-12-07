# Native reviews in Chef 0.3.0

Chef's native bridge runs the client's documented headless CLI on demand. Codex uses its `exec --json` collaboration events. Claude Code uses `--print --output-format stream-json` and a restricted subagent. The bridge requires a matching spawn or Agent call, a distinct child identity, a completed child result and the exact child packet. It ignores the parent model's narrative as a source of approvals.

Select a trusted absolute native binary path. On Windows supply the native .exe. Inspect the scope first, then use `--authorize-native` to authorize sending the packet and using the host account. Use `--timeout` to bound each call. The subprocess runs in a fresh empty working directory. Codex uses a read-only sandbox and never requests interactive approvals. Its installed configuration and OS controls still govern reads, enabled tools and network access. Run it under a trusted restricted profile. Claude uses the options listed in CLAUDE_NATIVE.md.

```powershell
python .\chef.pyz native-advise demo architecture 'Propose a bounded synthetic fee check' --backend codex --executable $codexExe --authorize-native
python .\chef.pyz --root $project native-review plan-id 'Risk Inspector' --backend codex --executable $codexExe --authorize-native
```

The manual review command in v0.2.0 still records an unattested opinion. An observed native review records the role, exact reviewed file hashes, child ID, parent ID, test-status binding, executable SHA-256 and trace SHA-256. Full transcripts can contain source and are held temporarily during capture. A digest identifies the observed stream and cannot reconstruct it. Native review trust rests on the local operator, the selected executable and the integrity of the local OS and SQLite ledger. A planted binary or a privileged operator can manufacture local evidence. Separate sessions establish execution provenance, and a shared model or policy can still produce correlated judgments.

Native sources reviewed include [Codex headless documentation](https://developers.openai.com/codex/noninteractive), [Codex exec event definitions](https://github.com/openai/codex/blob/main/codex-rs/exec/src/exec_events.rs), [Codex event translation](https://github.com/openai/codex/blob/main/codex-rs/exec/src/event_processor_with_jsonl_output.rs), and [Claude headless documentation](https://code.claude.com/docs/en/headless). Chef consumes public interfaces and uses the installed harness as the delegation implementation. No upstream source or framework runtime was vendored. v0.2.0 methodology and licensing notes are in RESEARCH.md.

## Compatibility

Existing v0.2.0 plan and checkpoint records remain readable. An older client cannot discover the new separate commands. An audit should be planned and verified with the same release. Keep a backup before operating on valuable evidence.

The release tests use captured-shape fixtures and injected transport responses because they run without account credentials. These fixtures verify fail-closed behavior and show a valid evidence chain yielding APPROVED. CLI catalog discovery and plugin validators run separately. Live child event capture needs an authorized account and a client that emits the required event fields. Unknown shapes, rewritten prompts, missing child output and failed turns are rejected with no approval.
