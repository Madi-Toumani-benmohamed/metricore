#!/usr/bin/env bash
# SSH create script for persistent host
# Runs locally (on Windows via Git Bash/WSL) to prepare the remote host and emit connection JSON

set -euo pipefail

# Read configuration from environment variables, with fallbacks
# These can be overridden by orca.yaml passEnv or user environment
SSH_HOST="${ORCA_SSH_HOST:-dev}"
SSH_USER="${ORCA_SSH_USER:-}"
SSH_PORT="${ORCA_SSH_PORT:-22}"
SSH_IDENTITY_FILE="${ORCA_SSH_IDENTITY_FILE:-}"
SSH_JUMP_HOST="${ORCA_SSH_JUMP_HOST:-}"
SSH_PROXY_COMMAND="${ORCA_SSH_PROXY_COMMAND:-}"
PROJECT_ROOT="${ORCA_PROJECT_ROOT:-$HOME/metricore}"
REPO_URL="${ORCA_REPO_URL:-https://github.com/Madi-Toumani-benmohamed/metricore.git}"
REPO_REF="${ORCA_REPO_REF:-main}"

# Validate required parameters
if [ -z "$SSH_HOST" ]; then
  echo "ERROR: SSH_HOST not set (use ORCA_SSH_HOST or orca.yaml passEnv)" >&2
  exit 1
fi

# If SSH_USER not provided, try to extract from SSH config or use current user
if [ -z "$SSH_USER" ]; then
  SSH_USER=$(ssh -G "$SSH_HOST" 2>/dev/null | awk '/^user / {print $2}' | head -1)
  if [ -z "$SSH_USER" ]; then
    SSH_USER="$USER"
  fi
fi

# Build SSH options
ssh_opts=(-p "$SSH_PORT" -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10)

if [ -n "$SSH_IDENTITY_FILE" ]; then
  ssh_opts+=(-i "$SSH_IDENTITY_FILE")
fi

if [ -n "$SSH_JUMP_HOST" ] && [ -n "$SSH_PROXY_COMMAND" ]; then
  echo "ERROR: Set jump_host or proxy_command, not both" >&2
  exit 1
fi

if [ -n "$SSH_JUMP_HOST" ]; then
  ssh_opts+=(-J "$SSH_JUMP_HOST")
fi

if [ -n "$SSH_PROXY_COMMAND" ]; then
  ssh_opts+=(-o "ProxyCommand=$SSH_PROXY_COMMAND")
fi

SSH_TARGET="${SSH_USER}@${SSH_HOST}"

# Function to run command on remote host
remote_exec() {
  ssh "${ssh_opts[@]}" "$SSH_TARGET" "$1"
}

# 1. Ensure the repo is present and at the right commit on the host
echo "Syncing repository to $SSH_TARGET:$PROJECT_ROOT..." >&2

# Use printf %q to safely quote values for remote shell
remote_sync=$(cat <<'REMOTE_EOF'
set -euo pipefail
export GIT_TERMINAL_PROMPT=0
if [ ! -d "$PROJECT_ROOT/.git" ]; then
  git clone "$REPO_URL" "$PROJECT_ROOT"
fi
cd "$PROJECT_ROOT"
git fetch origin "$REPO_REF"
git checkout -B "$REPO_REF" FETCH_HEAD
REMOTE_EOF
)

# Execute the remote sync command
remote_exec "$(printf 'PROJECT_ROOT=%q REPO_URL=%q REPO_REF=%q bash -lc %q' \
  "$PROJECT_ROOT" "$REPO_URL" "$REPO_REF" "$remote_sync")" >&2

# 2. Verify opencode is available on the remote host
echo "Verifying opencode on remote host..." >&2
remote_exec "command -v opencode >/dev/null 2>&1 && opencode --version || echo 'opencode not found'" >&2

# 3. Verify Python environment
echo "Verifying Python environment on remote host..." >&2
remote_exec "cd '$PROJECT_ROOT' && python -c 'import reporting; print(\"Import OK\")'" >&2

# 4. Get the actual host IP/hostname for connection
# Use the SSH_HOST as provided (could be alias, IP, or hostname)
CONNECT_HOST="$SSH_HOST"
CONNECT_PORT="$SSH_PORT"
CONNECT_USER="$SSH_USER"

# 5. Emit the SSH connection block as JSON
# Use node to safely construct JSON
node -e '
const host = process.argv[1];
const port = Number(process.argv[2]);
const user = process.argv[3];
const idf = process.argv[4];
const jh = process.argv[5];
const pc = process.argv[6];
const root = process.argv[7];

const target = {
  label: "per-workspace-host",
  host,
  port,
  username: user
};
if (idf) target.identityFile = idf;
if (jh) target.jumpHost = jh;
if (pc) target.proxyCommand = pc;

const result = {
  schemaVersion: 1,
  connection: {
    type: "ssh",
    projectRoot: root,
    target
  }
};
console.log(JSON.stringify(result));
' "$CONNECT_HOST" "$CONNECT_PORT" "$CONNECT_USER" \
  "$SSH_IDENTITY_FILE" "$SSH_JUMP_HOST" "$SSH_PROXY_COMMAND" "$PROJECT_ROOT"