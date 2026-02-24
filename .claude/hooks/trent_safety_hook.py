#!/usr/bin/env python3
"""
Trent Safety Hook — Hard enforcement layer for dangerous commands and secret exposure.

PreToolUse hook that:
- Blocks dangerous Bash commands (rm -rf, chmod on security files, network services, etc.)
- Scans Edit/Write content for secret patterns (API keys, tokens, passwords)

Exit codes:
  0 = allow (safe operation)
  2 = block (dangerous operation, shows warning to Claude)
"""

import json
import os
import re
import sys
import tempfile

# ─── Dangerous command patterns ───────────────────────────────────────────────

DANGEROUS_BASH_PATTERNS = [
    # Destructive deletion
    (r'\brm\s+(-[a-zA-Z]*r[a-zA-Z]*\s+|.*-rf\s+)', "DESTRUCTIVE: This rm command recursively deletes files. Trent must confirm exactly what will be deleted."),
    # Permission changes on security files
    (r'\bchmod\b.*\.env', "SECURITY: Changing permissions on .env (the secrets file). This could expose all API keys if set wrong."),
    (r'\bchmod\b.*openclaw\.json', "SECURITY: Changing permissions on openclaw.json (the locked config). This file should stay chmod 444."),
    # Network services (the incident that started this project)
    (r'python[23]?\s+.*-m\s+http', "CRITICAL: Spawning an HTTP server. This was the exact incident that exposed workspace files publicly. BLOCKED."),
    (r'\bnc\s+.*-l', "CRITICAL: Starting a network listener with netcat. This could expose the server. BLOCKED."),
    (r'http\.createServer|\.listen\s*\(', "CRITICAL: Creating a network service. Agents must never bind to ports. BLOCKED."),
    (r'\bsocat\b.*TCP-LISTEN', "CRITICAL: Starting a network listener with socat. BLOCKED."),
    # Unsafe git operations
    (r'\bgit\s+push\b', "CAUTION: git push sends code to GitHub. Verify no secrets are in the commit first."),
    (r'\bgit\s+add\s+(-A|\.)\s*$', "SECURITY: 'git add .' or 'git add -A' stages ALL files including .env and credentials. Use specific file names instead."),
    # Piped script execution
    (r'curl\s.*\|\s*(sh|bash|python|node)', "CRITICAL: Downloading and executing a script from the internet. BLOCKED."),
    (r'wget\s.*\|\s*(sh|bash|python|node)', "CRITICAL: Downloading and executing a script from the internet. BLOCKED."),
    # Arbitrary code execution
    (r'\beval\s', "CAUTION: eval executes arbitrary code. Explain to Trent exactly what this will run."),
    # Destructive disk operations
    (r'\bmkfs\b', "CRITICAL: Formatting a disk. This destroys all data on the disk. BLOCKED."),
    (r'\bdd\s+if=', "CRITICAL: dd writes raw data to disks. Can destroy entire filesystems. BLOCKED."),
    (r'>\s*/dev/', "CRITICAL: Writing directly to a device file. BLOCKED."),
    # Editing locked config directly on VPS
    (r'(nano|vim?|vi)\s.*openclaw\.json', "SECURITY: Directly editing the locked config file. Changes should go through the template + deploy flow."),
    # Systemd stop without context
    (r'systemctl\s+stop\s+openclaw', "CAUTION: Stopping the agent gateway. The agent will go offline until restarted. Trent must confirm."),
    # Kill commands
    (r'\bkill\s+-9', "CAUTION: Force-killing a process. This doesn't allow graceful shutdown. Trent must confirm."),
    (r'\bkillall\b', "CAUTION: Killing all processes matching a name. Trent must confirm exactly which process."),
]

# Commands that are always safe (read-only)
SAFE_PATTERNS = [
    r'^\s*ls\b',
    r'^\s*cat\b',
    r'^\s*head\b',
    r'^\s*tail\b',
    r'^\s*grep\b',
    r'^\s*rg\b',
    r'^\s*find\b',
    r'^\s*wc\b',
    r'^\s*df\b',
    r'^\s*du\b',
    r'^\s*ss\b',
    r'^\s*stat\b',
    r'^\s*file\b',
    r'^\s*which\b',
    r'^\s*whoami\b',
    r'^\s*date\b',
    r'^\s*uptime\b',
    r'^\s*echo\b',
    r'^\s*pwd\b',
    r'openclaw\s+(gateway\s+)?(health|status|doctor)',
    r'systemctl\s+(status|is-active|is-enabled)',
    r'journalctl\b',
    r'openclaw\s+cron\s+list',
    r'openclaw\s+channels\s+(list|status)',
    r'openclaw\s+skills\s+list',
    r'^\s*git\s+(status|log|diff|branch|show)',
]

# ─── Secret patterns ──────────────────────────────────────────────────────────

SECRET_PATTERNS = [
    (r'sk-ant-[a-zA-Z0-9_-]{20,}', "Anthropic API key detected"),
    (r'sk-[a-zA-Z0-9]{20,}', "OpenAI API key detected"),
    (r'ghp_[a-zA-Z0-9]{30,}', "GitHub Personal Access Token detected"),
    (r'gho_[a-zA-Z0-9]{30,}', "GitHub OAuth token detected"),
    (r'github_pat_[a-zA-Z0-9_]{30,}', "GitHub Fine-grained PAT detected"),
    (r'xoxb-[a-zA-Z0-9-]{20,}', "Slack Bot Token detected"),
    (r'xoxp-[a-zA-Z0-9-]{20,}', "Slack User Token detected"),
    (r'shpat_[a-zA-Z0-9]{20,}', "Shopify Access Token detected"),
    (r'AIza[a-zA-Z0-9_-]{30,}', "Google API key detected"),
    (r'\b[0-9]+:[A-Za-z0-9_-]{35,}', "Telegram Bot Token detected"),
    (r'(api[_-]?key|secret[_-]?key|access[_-]?token|api[_-]?secret|password)\s*[=:]\s*["\']?[a-zA-Z0-9_/+=-]{20,}', "Generic credential pattern detected"),
]

# ─── Session state (warn once per pattern per session) ────────────────────────

def get_state_file():
    session_id = os.environ.get("CLAUDE_SESSION_ID", "default")
    return os.path.join(tempfile.gettempdir(), f"trent_safety_{session_id}.json")

def load_state():
    state_file = get_state_file()
    if os.path.exists(state_file):
        try:
            with open(state_file, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {"warned": []}
    return {"warned": []}

def save_state(state):
    state_file = get_state_file()
    try:
        with open(state_file, "w") as f:
            json.dump(state, f)
    except IOError:
        pass

def already_warned(key):
    state = load_state()
    return key in state.get("warned", [])

def mark_warned(key):
    state = load_state()
    if "warned" not in state:
        state["warned"] = []
    state["warned"].append(key)
    save_state(state)

# ─── Main logic ───────────────────────────────────────────────────────────────

def check_bash_command(command):
    """Check a bash command for dangerous patterns. Returns (safe, message)."""
    if not command:
        return True, ""

    # Extract the core command from SSH wrappers
    core_command = command
    ssh_match = re.search(r'ssh\s+[^"]*"([^"]+)"', command)
    if ssh_match:
        core_command = ssh_match.group(1)
    ssh_match2 = re.search(r"ssh\s+[^']*'([^']+)'", command)
    if ssh_match2:
        core_command = ssh_match2.group(1)

    # Check both the full command and the core command inside SSH
    for check_cmd in [command, core_command]:
        # Check if it matches a safe pattern
        is_safe = False
        for pattern in SAFE_PATTERNS:
            if re.search(pattern, check_cmd):
                is_safe = True
                break

        if is_safe:
            continue

        # Check for dangerous patterns
        for pattern, message in DANGEROUS_BASH_PATTERNS:
            if re.search(pattern, check_cmd, re.IGNORECASE):
                return False, message

    return True, ""


def check_file_content(content):
    """Check file content for secret patterns. Returns (safe, message)."""
    if not content:
        return True, ""

    for pattern, message in SECRET_PATTERNS:
        if re.search(pattern, content):
            return False, f"SECRET DETECTED: {message}. This content must not be written to a file. Remove the credential before proceeding."

    return True, ""


def main():
    try:
        input_data = json.loads(sys.stdin.read())
    except (json.JSONDecodeError, IOError):
        sys.exit(0)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})

    if tool_name == "Bash":
        command = tool_input.get("command", "")
        safe, message = check_bash_command(command)

        if not safe:
            warn_key = f"bash:{command[:80]}"

            if already_warned(warn_key):
                # Already warned once this session, allow retry (user confirmed)
                sys.exit(0)

            mark_warned(warn_key)
            print(f"SAFETY HOOK BLOCKED\n\n{message}\n\nTrent must explicitly confirm this operation before it can proceed.", file=sys.stderr)
            sys.exit(2)

    elif tool_name in ("Edit", "Write", "MultiEdit"):
        # Check all content fields
        content_fields = ["content", "new_string"]
        for field in content_fields:
            content = tool_input.get(field, "")
            if content:
                safe, message = check_file_content(content)
                if not safe:
                    file_path = tool_input.get("file_path", "unknown file")
                    warn_key = f"secret:{file_path}"

                    if already_warned(warn_key):
                        sys.exit(0)

                    mark_warned(warn_key)
                    print(f"SAFETY HOOK BLOCKED\n\n{message}\n\nFile: {file_path}", file=sys.stderr)
                    sys.exit(2)

    sys.exit(0)


if __name__ == "__main__":
    main()
