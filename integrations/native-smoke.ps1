param(
    [ValidateSet('codex','claude')][string]$Backend = 'codex',
    [string]$Executable,
    [switch]$AuthorizeNative
)
$ErrorActionPreference = 'Stop'
$packageRoot = Split-Path -Parent $PSScriptRoot
if (!$Executable) {
    $npmPackage = if ($Backend -eq 'codex') { '@openai/codex' } else { '@anthropic-ai/claude-code' }
    $packageDir = Join-Path $env:APPDATA "npm/node_modules/$npmPackage"
    $command = Get-Command "$Backend.exe" -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($command) { $Executable = $command.Source }
    elseif (Test-Path $packageDir) {
        $binary = Get-ChildItem -LiteralPath $packageDir -Recurse -File -Filter "$Backend.exe" | Select-Object -First 1
        if ($binary) { $Executable = $binary.FullName }
    }
}
if (!$Executable -or !(Test-Path -LiteralPath $Executable -PathType Leaf)) { throw 'Pass -Executable with the trusted absolute native .exe path.' }
& $Executable --version
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if ($Backend -eq 'codex') {
    $statusText = (& $Executable login status 2>&1 | Out-String)
    if ($LASTEXITCODE -ne 0 -or $statusText -notmatch 'Logged in using ChatGPT') {
        throw 'This smoke requires Codex ChatGPT account authentication.'
    }
} else {
    $auth = (& $Executable auth status 2>$null | Out-String | ConvertFrom-Json)
    if (!$auth.loggedIn -or $auth.authMethod -ne 'claude.ai') { throw 'This smoke requires Claude subscription authentication.' }
}
if (!$AuthorizeNative) { Write-Output 'Authentication checked. Use -AuthorizeNative to run synthetic inference.'; exit 0 }
if ($env:OPENAI_API_KEY -or $env:ANTHROPIC_API_KEY -or $env:ANTHROPIC_AUTH_TOKEN) { throw 'An API credential is configured. Use a subscription-only shell for this smoke.' }
$fixture = Join-Path (Get-Location) ('chef-native-smoke-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $fixture | Out-Null
Write-Output "Synthetic evidence directory $fixture"
Push-Location -LiteralPath $packageRoot
try {
    python -B -m chefcore --root $fixture native-advise synthetic advisory 'Independently propose one test for exact decimal addition. Put your proposal in answer.recommendation.' --backend $Backend --executable $Executable --authorize-native --timeout 90
    $result = $LASTEXITCODE
} finally { Pop-Location }
exit $result
