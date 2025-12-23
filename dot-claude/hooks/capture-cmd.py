#!/usr/bin/env python3
"""
Claude Code hook to capture bash commands for fzf history.
Filters out noisy commands via blocklist.
"""

import json
import os
import re
import sys
from pathlib import Path

BLOCKLIST_FILE = Path.home() / ".claude" / "blocklist.txt"
HISTORY_FILE = Path.home() / ".claude_cmd_history"
MAX_LINES = 3  # Skip commands with more than this many lines

# Patterns for detecting secrets (skip commands containing these)
SECRET_PATTERNS = [
    r"(?i)(api[_-]?key|token|password|passwd|secret|bearer)[=:\s]+\S+",
    r"sk-[a-zA-Z0-9]{20,}",  # OpenAI keys
    r"ghp_[a-zA-Z0-9]{36}",  # GitHub PATs
    r"gho_[a-zA-Z0-9]{36}",  # GitHub OAuth
    r"github_pat_[a-zA-Z0-9_]{22,}",  # GitHub fine-grained PATs
    r"xox[baprs]-[a-zA-Z0-9-]+",  # Slack tokens
    r"AKIA[0-9A-Z]{16}",  # AWS access keys
]


def load_blocklist() -> list[str]:
    """Load blocklist prefixes from config file."""
    if not BLOCKLIST_FILE.exists():
        return []

    prefixes = []
    for line in BLOCKLIST_FILE.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            prefixes.append(line)
    return prefixes


def is_blocked(cmd: str, prefixes: list[str]) -> bool:
    """Check if command starts with any blocked prefix."""
    cmd = cmd.strip()
    for prefix in prefixes:
        if cmd == prefix or cmd.startswith(prefix + " "):
            return True
    return False


def contains_secrets(cmd: str) -> bool:
    """Check if command contains potential secrets."""
    return any(re.search(pattern, cmd) for pattern in SECRET_PATTERNS)


def is_multiline(cmd: str) -> bool:
    """Check if command has too many lines (inline scripts, heredocs, etc)."""
    return cmd.count("\n") >= MAX_LINES


def secure_open_append(path: Path):
    """Open file for append with secure permissions (0600)."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    return os.fdopen(fd, "a")


def append_to_history(cmd: str) -> None:
    """Append command to history file, deduping."""
    cmd = cmd.strip()
    if not cmd:
        return

    existing = set()
    if HISTORY_FILE.exists():
        existing = set(HISTORY_FILE.read_text().splitlines())

    if cmd not in existing:
        with secure_open_append(HISTORY_FILE) as f:
            f.write(cmd + "\n")


def main():
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)

    if data.get("tool_name") != "Bash":
        sys.exit(0)

    command = data.get("tool_input", {}).get("command", "")
    if not command:
        sys.exit(0)

    blocklist = load_blocklist()
    if (
        not is_blocked(command, blocklist)
        and not contains_secrets(command)
        and not is_multiline(command)
    ):
        append_to_history(command)

    sys.exit(0)


if __name__ == "__main__":
    main()
