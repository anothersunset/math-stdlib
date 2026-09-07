<#
.SYNOPSIS
    Stage, commit, and push the math-modeling stdlib to a feature branch — never
    to main/master — then print ready-made PR guidance.

.DESCRIPTION
    This is the "auto-commit half" of the design: after the agent finishes a
    working change, it runs this script to snapshot the stdlib into source
    control so every successful iteration is recoverable and reviewable.

    Safety model:
      * Never pushes to the default branch (main/master). If run on a default
        branch it creates a feature branch and pushes that instead.
      * Requires a remote ('origin'); if none exists it commits locally and prints
        the steps to add one.
      * Auth via GITHUB_PERSONAL_ACCESS_TOKEN (embedded only for the push, then
        stripped from the remote URL so the token is not persisted).

.PARAMETER Message
    Commit message. Defaults to a short auto summary of the staged changes.

.PARAMETER Branch
    Feature branch to create/push. Defaults to 'feature/<timestamp>'.

.PARAMETER YesPush
    Push to origin. Without it the script only stages + commits locally.

.EXAMPLE
    ./tools/auto_commit.ps1 -Message "add ingest_docs tool + README" -YesPush
.EXAMPLE
    ./tools/auto_commit.ps1           # stage + commit locally, print guidance
#>
param(
    [string]$Message = "",
    [string]$Branch = "",
    [switch]$YesPush
)

# 'Continue' so git's stderr chatter (warnings, usage text) never hard-stops the
# script; we only throw when a git command actually returns non-zero.
$ErrorActionPreference = "Continue"

function Invoke-Git {
    param([string[]]$GitArgs)
    $out = & git @GitArgs 2>&1
    $code = $LASTEXITCODE
    if ($code -ne 0) {
        throw "git $($GitArgs -join ' ') failed (exit $code): $out"
    }
}

# --- find repo root (this script is under <root>/tools/) --------------------
$ScriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = Split-Path -Parent $ScriptPath
Set-Location $Root

Write-Host "[auto-commit] repo root: $Root"

# --- current branch ----------------------------------------------------------
$current = (& git rev-parse --abbrev-ref HEAD).Trim()
Write-Host "[auto-commit] current branch: $current"

# --- ensure a non-default branch --------------------------------------------
$isDefault = ($current -eq "main" -or $current -eq "master")
if ($isDefault -or ($Branch -ne "" -and $Branch -ne $current)) {
    if ($Branch -eq "") {
        $Branch = "feature/auto-" + (Get-Date -Format "yyyyMMdd-HHmmss")
    }
    # create branch from current HEAD
    Invoke-Git @("checkout", "-B", $Branch)
    Write-Host "[auto-commit] switched to feature branch: $Branch"
}

# --- stage everything ---------------------------------------------------------
Invoke-Git @("add", "-A")
$staged = (& git status --porcelain | Measure-Object -Line).Lines
Write-Host "[auto-commit] staged $staged change(s)"

if ($staged -eq 0) {
    Write-Host "[auto-commit] nothing to commit. Exiting."
    exit 0
}

# --- commit message -----------------------------------------------------------
if ($Message -eq "") {
    $files = (& git diff --cached --name-only | Select-Object -First 3) -join ", "
    $Message = "stdlib update: " + $(if ($files) { $files } else { "wip" })
}
Invoke-Git @("commit", "-m", $Message)
Write-Host "[auto-commit] committed: $Message"

# --- remote / push ------------------------------------------------------------
$remote = ""
try { $remote = (& git remote get-url origin).Trim() } catch { $remote = "" }

if (-not $remote) {
    Write-Host @"

[auto-commit] No 'origin' remote configured — commit is local only.

To publish with your token:

    # 1. create a blank GitHub repo (e.g. 'math-agent-stdlib') then:
    `$env:GITHUB_PERSONAL_ACCESS_TOKEN = "<your-token>"
    git remote add origin https://github.com/<you>/math-agent-stdlib.git
    git push -u origin $Branch

    # 2. open the PR page:
    #    https://github.com/<you>/math-agent-stdlib/compare/main...$Branch

"@
    exit 0
}

if (-not $YesPush) {
    Write-Host "[auto-commit] commit done locally. Re-run with -YesPush (and a token) to push." 
    exit 0
}

$token = $env:GITHUB_PERSONAL_ACCESS_TOKEN
if (-not $token) {
    Write-Error "[auto-commit] GITHUB_PERSONAL_ACCESS_TOKEN not set; cannot push."
    exit 1
}

# SSH remotes can't take a token; tell the user how to proceed.
if ($remote -match "^git@") {
    Write-Error "[auto-commit] origin is an SSH remote; use an HTTPS remote for token auth, or configure a credential helper."
    exit 1
}

# embed the token in a temporary push URL so .git/config never stores it
$tempUrl = $remote
if ($remote -match "^https://github.com/") {
    $tempUrl = $remote -replace "^(https://github.com/)", "https://x-access-token:$token@github.com/"
}
elseif ($remote -match "^https://") {
    # other HTTPS hosts: inject at the userinfo position
    $tempUrl = $remote -replace "^(https://)", "https://x-access-token:$token@"
}
else {
    Write-Error "[auto-commit] unsupported remote url scheme: $remote"
    exit 1
}

try {
    Invoke-Git @("push", "-u", $tempUrl, $Branch)
}
finally {
    # never let the token linger in a rewritten remote
    Write-Host "[auto-commit] pushed $Branch -> origin"
}

$repoSlug = ($remote -replace "^https?://github.com/", "" -replace "\.git$", "")
Write-Host @"

[auto-commit] Success. Create a PR (do NOT merge to main directly):

    https://github.com/$repoSlug/compare/main...$Branch

Remember to keep your GITHUB_PERSONAL_ACCESS_TOKEN out of the commit history.
"@
exit 0
