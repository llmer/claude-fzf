#!/usr/bin/env python3
"""
Import Bash commands from Claude Code session transcripts.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECTS_DIR = Path.home() / ".claude" / "projects"
BLOCKLIST_FILE = Path.home() / ".claude" / "blocklist.txt"
HISTORY_FILE = Path.home() / ".claude_cmd_history"
MAX_LINES = 3  # Skip commands with more than this many lines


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


def is_multiline(cmd: str) -> bool:
    """Check if command has too many lines."""
    return cmd.count("\n") >= MAX_LINES


def parse_timestamp(ts: str) -> datetime:
    """Parse ISO 8601 timestamp."""
    # Handle both with and without milliseconds
    ts = ts.replace("Z", "+00:00")
    return datetime.fromisoformat(ts)


def extract_commands(file_path: Path, cutoff: datetime | None) -> list[tuple[datetime, str]]:
    """Extract Bash commands from a transcript file."""
    commands = []

    try:
        with open(file_path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue

                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue

                # Check timestamp
                ts_str = entry.get("timestamp")
                if not ts_str:
                    continue

                try:
                    ts = parse_timestamp(ts_str)
                except ValueError:
                    continue

                if cutoff and ts < cutoff:
                    continue

                # Check for Bash tool use
                message = entry.get("message", {})
                content = message.get("content", [])

                if not isinstance(content, list):
                    continue

                for item in content:
                    if not isinstance(item, dict):
                        continue
                    if item.get("name") == "Bash":
                        cmd = item.get("input", {}).get("command", "")
                        if cmd:
                            commands.append((ts, cmd.strip()))

    except (OSError, IOError):
        pass

    return commands


def main():
    parser = argparse.ArgumentParser(
        description="Import Bash commands from Claude Code transcripts"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Import from last N days (default: 30)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Import all history (ignores --days)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be imported without writing",
    )
    args = parser.parse_args()

    # Calculate cutoff
    cutoff = None
    if not args.all:
        cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)

    # Load blocklist
    blocklist = load_blocklist()

    # Load existing history for dedup
    existing = set()
    if HISTORY_FILE.exists():
        existing = set(HISTORY_FILE.read_text().splitlines())

    # Find all transcript files
    if not PROJECTS_DIR.exists():
        print(f"No projects directory found at {PROJECTS_DIR}")
        sys.exit(1)

    transcript_files = list(PROJECTS_DIR.glob("*/agent-*.jsonl"))
    if not transcript_files:
        print("No transcript files found")
        sys.exit(1)

    # Extract commands (skip symlinks for security)
    all_commands = []
    projects_resolved = PROJECTS_DIR.resolve()
    for tf in transcript_files:
        # Skip symlinks
        if tf.is_symlink():
            continue
        # Verify file is under projects dir (prevent path traversal)
        try:
            if not str(tf.resolve()).startswith(str(projects_resolved)):
                continue
        except (OSError, ValueError):
            continue
        commands = extract_commands(tf, cutoff)
        all_commands.extend(commands)

    # Sort by timestamp
    all_commands.sort(key=lambda x: x[0])

    # Filter and dedupe
    new_commands = []
    seen = set(existing)
    for ts, cmd in all_commands:
        if cmd in seen:
            continue
        if is_blocked(cmd, blocklist):
            continue
        if is_multiline(cmd):
            continue
        seen.add(cmd)
        new_commands.append((ts, cmd))

    # Report
    time_range = "all time" if args.all else f"last {args.days} days"
    print(f"Scanned {len(transcript_files)} transcript files ({time_range})")
    print(f"Found {len(all_commands)} total Bash commands")
    print(f"After filtering: {len(new_commands)} new commands")

    if args.dry_run:
        print("\nDry run - commands that would be imported:")
        for ts, cmd in new_commands[:20]:
            print(f"  {cmd}")
        if len(new_commands) > 20:
            print(f"  ... and {len(new_commands) - 20} more")
    else:
        if new_commands:
            # Secure file permissions (0600)
            fd = os.open(HISTORY_FILE, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a") as f:
                for ts, cmd in new_commands:
                    f.write(cmd + "\n")
            print(f"\nAppended {len(new_commands)} commands to {HISTORY_FILE}")
        else:
            print("\nNo new commands to import")


if __name__ == "__main__":
    main()
