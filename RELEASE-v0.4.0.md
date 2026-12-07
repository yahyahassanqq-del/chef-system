# v0.4.0 engineering preview

See CHECKPOINT.md for the recovered baseline, source provenance and Windows native workflow commands. The earlier release ZIPs and their reports remain the reproducibility baseline.

## Verification

An authenticated Codex CLI smoke used the existing ChatGPT subscription and a synthetic prompt. The child transport stopped during App Server startup with SQLite code 14 on the Windows Codex state database. It produced no child receipt. Claude Code reported no signed-in account. Run integrations/native-smoke.ps1 from ordinary PowerShell for local verification. Pass -AuthorizeNative to execute the synthetic consultation. integrations/INSTALL.md documents the marketplace commands.

The offline ForgeFlowFX integration exercises independent-role proposals, challenge, bounded code materialization, test execution and separate test-host review receipts. Fixture approvals demonstrate gate behavior. The completed native workflow still requires real authenticated child receipts. No live broker is involved.

The regression suite adds selective model escalation, durable workflow replay and a gate race test. The gate now checks that the evidence history is current inside the transaction that records acceptance. A concurrent publication stops that acceptance attempt. Pending native operations with uncertain outcomes stop automatic replay to avoid duplicate dispatch.

## Integration boundaries

The ForgeFlowFX example drives Chef's public CLI and Python interfaces against a synthetic workspace. The ForgeFlow repository has separate integration work outstanding. Native approvals depend on the integrity of the chosen executable, operating-system account and ledger. Local PowerShell instructions preserve the user's existing client settings and require the client's normal authentication.
