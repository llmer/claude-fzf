#!/usr/bin/env python3
"""Manage Claude Code settings.json hook registration."""

import json
import os
import sys
import tempfile
from pathlib import Path

SETTINGS = Path.home() / ".claude" / "settings.json"
HOOK_FILE = Path(__file__).parent.parent / "dot-claude" / "settings.hook.json"
HOOK_ID = "capture-cmd"


def load_settings():
    if not SETTINGS.exists():
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        return {"hooks": {"PostToolUse": []}}
    return json.loads(SETTINGS.read_text())


def save_settings(data):
    """Atomic write with secure permissions."""
    content = json.dumps(data, indent=2)
    with tempfile.NamedTemporaryFile(
        mode="w", dir=SETTINGS.parent, delete=False, suffix=".tmp"
    ) as f:
        f.write(content)
        temp_path = f.name
    os.chmod(temp_path, 0o600)
    os.rename(temp_path, SETTINGS)  # Atomic on POSIX


def has_hook(settings):
    hooks = settings.get("hooks", {}).get("PostToolUse", [])
    return any(HOOK_ID in str(h) for h in hooks)


def remove_hook(settings):
    if "hooks" in settings and "PostToolUse" in settings["hooks"]:
        settings["hooks"]["PostToolUse"] = [
            h for h in settings["hooks"]["PostToolUse"] if HOOK_ID not in str(h)
        ]
    return settings


def install():
    settings = load_settings()
    hook = json.loads(HOOK_FILE.read_text())

    settings.setdefault("hooks", {}).setdefault("PostToolUse", [])

    if has_hook(settings):
        settings = remove_hook(settings)
        settings["hooks"]["PostToolUse"].append(hook)
        print("Upgrading hook in settings.json")
    else:
        settings["hooks"]["PostToolUse"].append(hook)
        print("Registering hook in settings.json")

    save_settings(settings)


def uninstall():
    if not SETTINGS.exists():
        return

    settings = load_settings()
    if has_hook(settings):
        settings = remove_hook(settings)
        save_settings(settings)
        print("Removed hook from settings.json")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "install"
    {"install": install, "uninstall": uninstall}.get(cmd, install)()
