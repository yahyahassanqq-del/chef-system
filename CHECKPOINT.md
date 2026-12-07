# Chef System v0.4 development checkpoint

The Windows workspace and the v0.3.0 source manifest agreed for every existing source file checked before development. No additional source files or newer release ZIP appeared. The v0.3.0 clean-extraction run recorded 53 passes and one Windows hard-link permission skip. Both earlier releases are in the sibling outputs directory. Continue from chef-v040.

## Native verification

At intake on December 3, 2026, the Codex CLI reported a ChatGPT login. The Claude CLI reported loggedIn false. Login state alone cannot establish child execution. A successful native run must produce an observed child result, revision-bound reviews and the final verification event. Use a new synthetic workspace with the broker restriction enabled. The bundled native FX example contains its own fixed test oracle.

```powershell
$env:FFX_NO_BROKER_ORDERS = '1'
$codexExe = (Get-ChildItem "$env:APPDATA\npm\node_modules\@openai\codex" -Recurse -File -Filter codex.exe | Select-Object -First 1).FullName
codex login status
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ('chef-fx-' + [guid]::NewGuid()))
python -m examples.native_fx --backend codex --executable $codexExe --workspace $run.FullName --authorize-native
python -m chefcore --root $run.FullName status synthetic-fees-native --detail
```

For Claude, use the same example with `--backend claude` and the installed `claude.exe` after `claude auth status` confirms login. See integrations/INSTALL.md for the local marketplaces. Run source commands from the directory that contains chefcore and examples.

## Design provenance

Chef reuses the installed Codex and Claude dispatchers. Its selective consultation follows the [Claude Advisor workflow](https://code.claude.com/docs/en/advisor). The [community advice skill](https://github.com/jleechanorg/jleechan-skills) informs independent critique and evidence traceability. [Superpowers](https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md) informs bounded specialist assignments and separate review. No upstream prompt, script or runtime was imported for this increment. Chef owns its routing, SQLite evidence logic and acceptance checks. RESEARCH.md records the prior reviewed revisions and license inventory.
