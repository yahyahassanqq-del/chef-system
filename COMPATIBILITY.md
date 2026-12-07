# Prototype and client compatibility

The inspected local download of Chef Advisor v0.1.0 contains four files: a README, one skill and the Codex and Claude manifests. ZIP SHA-256: a61fb01c6e0532fa68064b17055ccc7e77a60ca466d5b5053e4657439e32568e. The attachment metadata and local copy match in name and byte count (4,310). Byte inspection took place after initial implementation, during release reconciliation. The original download was left intact.

The prototype's QUICK, ADVISE and AUDIT instructions introduced selective escalation, revision binding and two independent reviewers including an adversarial reviewer for audits. This release implements those audit requirements in the CLI and treats native handoffs as pending until independent execution is attested. Automated file inspection and direct model execution remain separate operations.

## Local client checks

On Windows, `claude plugin validate ./chef/integrations/native` passed with a warning about missing author metadata. `codex --version` returned 0.160.0. `codex plugin --help` listed marketplace commands. Codex reported access denied creating optional PATH aliases. These commands did not exercise inference, agent delegation, Work installation or VS Code discovery.

To smoke-test Claude from the extracted directory run `claude --plugin-dir ./integrations/native`, open the skills menu, and check for chef-inspect. For Codex copy integrations/native/skills/chef-inspect into a disposable project's .agents/skills directory and integrations/codex-agent/chef-advisor.toml into .codex/agents. Open that project in the CLI or VS Code and inspect the available skills. Invoking a model consumes the host account's usage. For ChatGPT Work the portable CLI requires an authorized local executor. Direct plugin installation and managed review attestation remain unverified.

The comparative fixture measures scripted defect checks. Hosted model selection, automatic implementation by native workers, and the quality of independent model debate remain outside the verified release scope.
