#!/usr/bin/env powershell
<#
.SYNOPSIS
    SSH create script for persistent host (Windows PowerShell 5.1 compatible)
.DESCRIPTION
    Prepares the remote SSH host and emits connection JSON for Orca per-workspace environments.
#>

param(
    [string]$SshHost = "",
    [string]$SshUser = "",
    [string]$SshPort = "22",
    [string]$SshIdentityFile = "",
    [string]$SshJumpHost = "",
    [string]$SshProxyCommand = "",
    [string]$ProjectRoot = "",
    [string]$RepoUrl = "",
    [string]$RepoRef = "main"
)

$ErrorActionPreference = 'Stop'

# Resolve parameters from environment variables if not provided
if (-not $SshHost) { $SshHost = $env:ORCA_SSH_HOST }
if (-not $SshHost) { $SshHost = "dev" }

if (-not $SshUser) { $SshUser = $env:ORCA_SSH_USER }
if (-not $SshPort -or $SshPort -eq "22") { $SshPort = $env:ORCA_SSH_PORT }
if (-not $SshPort) { $SshPort = "22" }

if (-not $SshIdentityFile) { $SshIdentityFile = $env:ORCA_SSH_IDENTITY_FILE }
if (-not $SshJumpHost) { $SshJumpHost = $env:ORCA_SSH_JUMP_HOST }
if (-not $SshProxyCommand) { $SshProxyCommand = $env:ORCA_SSH_PROXY_COMMAND }

if (-not $ProjectRoot) { $ProjectRoot = $env:ORCA_PROJECT_ROOT }
if (-not $ProjectRoot) { $ProjectRoot = "/home/benmo/metricore" }

if (-not $RepoUrl) { $RepoUrl = $env:ORCA_REPO_URL }
if (-not $RepoUrl) { $RepoUrl = "https://github.com/Madi-Toumani-benmohamed/metricore.git" }

if (-not $RepoRef) { $RepoRef = $env:ORCA_REPO_REF }
if (-not $RepoRef) { $RepoRef = "main" }

# Validate required parameters
if (-not $SshHost) {
    Write-Error "ERROR: SSH_HOST not set (use ORCA_SSH_HOST or orca.yaml passEnv)"
    exit 1
}

# If SSH_USER not provided, try to extract from SSH config or use current user
if (-not $SshUser) {
    try {
        $sshConfigOutput = ssh -G $SshHost 2>$null
        if ($sshConfigOutput -match '^user\s+(\S+)') {
            $SshUser = $matches[1]
        } else {
            $SshUser = $env:USERNAME
        }
    } catch {
        $SshUser = $env:USERNAME
    }
}

# Build SSH options
$sshOpts = @(
    "-p", $SshPort,
    "-o", "BatchMode=yes",
    "-o", "StrictHostKeyChecking=yes",
    "-o", "ConnectTimeout=10"
)

if ($SshIdentityFile) {
    $sshOpts += "-i", $SshIdentityFile
}

if ($SshJumpHost -and $SshProxyCommand) {
    Write-Error "ERROR: Set jump_host or proxy_command, not both"
    exit 1
}

if ($SshJumpHost) {
    $sshOpts += "-J", $SshJumpHost
}

if ($SshProxyCommand) {
    $sshOpts += "-o", "ProxyCommand=$SshProxyCommand"
}

$sshTarget = "$SshUser@$SshHost"

# Function to run command on remote host
function Invoke-RemoteCommand {
    param([string]$Command)
    & ssh @sshOpts $sshTarget $Command
}

# 1. Ensure the repo is present at the right commit on the host
[Console]::Error.WriteLine(("Syncing repository to {0}:{1}..." -f $sshTarget, $ProjectRoot))

$remoteSync = @"
set -euo pipefail
export GIT_TERMINAL_PROMPT=0
if [ ! -d "$ProjectRoot/.git" ]; then
  git clone "$RepoUrl" "$ProjectRoot"
fi
cd "$ProjectRoot"
git fetch origin "$RepoRef"
git checkout -B "$RepoRef" FETCH_HEAD
"@

Invoke-RemoteCommand $remoteSync

# 2. Verify opencode is available on the remote host
[Console]::Error.WriteLine("Verifying opencode on remote host...")
Invoke-RemoteCommand "command -v opencode >/dev/null 2>&1 && opencode --version || echo 'opencode not found'"

# 3. Verify Python environment
[Console]::Error.WriteLine("Verifying Python environment on remote host...")
Invoke-RemoteCommand "cd '$ProjectRoot' && python -c 'import reporting; print(\"Import OK\")'"

# 4. Emit the SSH connection block as JSON
$target = @{
    label = "per-workspace-host"
    host = $SshHost
    port = [int]$SshPort
    username = $SshUser
}

if ($SshIdentityFile) { $target.identityFile = $SshIdentityFile }
if ($SshJumpHost) { $target.jumpHost = $SshJumpHost }
if ($SshProxyCommand) { $target.proxyCommand = $SshProxyCommand }

$result = @{
    schemaVersion = 1
    connection = @{
        type = "ssh"
        projectRoot = $ProjectRoot
        target = $target
    }
}

# Output JSON to stdout (compressed, no whitespace)
$result | ConvertTo-Json -Compress -Depth 6