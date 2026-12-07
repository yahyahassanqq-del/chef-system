# Native client installation

Run these PowerShell commands from the extracted v0.3.0 release folder. Both catalogs use the selector `chef-system@chef-local`. These operations change the selected client's plugin configuration. Use a disposable account profile if testing config changes.

## Codex CLI

```powershell
codex plugin marketplace add (Resolve-Path .\integrations).Path
codex plugin add chef-system@chef-local
codex plugin list --marketplace chef-local --json
```

Start a new Codex session in an authorized project. Check for `chef-inspect` in `/skills`. For a desktop-only installation, select the Chef System Local source in the Plugins Directory after registering the marketplace. The Windows desktop host and VS Code user interface were outside the installation check.

To expose the two Codex custom agent profiles in a specific trusted project, copy the two files from `integrations/codex-agent` to that project's `.codex/agents/` directory. Check for existing files before copying. The plugin catalog distributes the skill. Codex custom agents use their documented project configuration directory. Ask Codex to use `chef_advisor` for a synthetic problem, then confirm the runtime reports a distinct subagent. Only do this when inference and disclosure are authorized.

The skill can call a globally installed `chef`. For a portable setup, give the agent the explicit trusted path to the release's `chef.pyz` and have it run `python <path> --root <project> status <task>`. Follow the release's native execution documentation for receipt collection. An installed plugin or a textual subagent claim is insufficient review evidence.

## Nonpersistent Codex discovery check

```powershell
$chefCatalog = (Resolve-Path .\integrations).Path.Replace('\','/')
$chefConfig = 'marketplaces.chef-local={source_type="local",source="' + $chefCatalog + '"}'
codex -c $chefConfig plugin marketplace list
codex -c $chefConfig plugin list --marketplace chef-local --available --json
```

On Windows, Codex 0.160.0 exited 0 for both commands and listed the 0.3.0 plugin as available. Its PATH alias creation warned about access denied. The discovery check left the user's plugin configuration untouched. The CLI installation sequence above remains a local smoke test for an authorized profile.

## Claude Code

```powershell
claude plugin validate .\integrations\native
claude plugin validate .\integrations
claude plugin marketplace add (Resolve-Path .\integrations).Path
claude plugin install chef-system@chef-local
claude plugin list --json
claude plugin details chef-system
```

For a temporary load, use `claude --plugin-dir (Resolve-Path .\integrations\native).Path`. Restart the client after marketplace installation. Use `/chef-system:chef-inspect` to check the skill and `/agents` to inspect discovered agents. Session-based tests may consume the account's model usage.

On Windows, Claude Code 2.1.287 ran the validation commands and installed the local plugin in an isolated `CLAUDE_CONFIG_DIR`. Marketplace registration, installation, listing and details each exited 0. Listing showed `chef-system@chef-local` enabled at version 0.3.0. Details discovered one skill, `chef-inspect`, and two agents, `chef-advisor` and `chef-risk-reviewer`. The smoke test exercised installation and component discovery without dispatching model work.

## Source inventory

The marketplace catalogs follow the official local schemas and use both clients' built-in installers. The definitions are original Chef code. There is no vendored marketplace installer, managed hook, or new dependency.

- [OpenAI plugin packaging](https://developers.openai.com/plugins/build/plugins)
- [Codex custom subagents](https://developers.openai.com/codex/subagents)
- [Claude Code marketplace creation](https://code.claude.com/docs/en/plugins/create-marketplace)
- [Claude Code subagent configuration](https://code.claude.com/docs/en/sub-agents)
