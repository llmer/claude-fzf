# claude-fzf

Capture Claude Code bash commands for fzf history search.

Built on [fzf](https://github.com/junegunn/fzf).

## Problem

Commands Claude runs don't appear in your shell history. So when you `ctrl+r` or use fzf, you can't find that useful one-liner Claude ran earlier.

## Solution

A Claude Code hook captures commands to `~/.claude_cmd_history`. A shell function `fzc` lets you search and recall them via fzf.

## How It Works

```
Claude Code runs bash command
         ↓
PostToolUse hook fires
         ↓
Filters applied:
  - Blocklist (git, ls, find, grep, etc.)
  - Secret detection (API keys, tokens)
  - Multi-line scripts (≥3 lines)
         ↓
Command appended to ~/.claude_cmd_history
         ↓
ctrl+g → fzf → command on your prompt
```

## Install

```bash
make install
```

Then add to `~/.zshrc`:

```bash
source ~/.claude/shell/fzc.zsh
```

Reload: `source ~/.zshrc`

## Usage

```bash
fzc              # claude history only (or ctrl+g)
fzf-history-all  # unified shell + claude (optional)
```

Select a command and it's placed on your command line, ready to edit or run.

## Keybinding

Set up `ctrl+g` for claude history:

```bash
make bind
source ~/.zshrc
```

Now `ctrl+g` opens claude history in fzf. Your `ctrl+r` stays unchanged.

## Filtering

Commands are filtered to keep only the useful stuff:

**Blocklist** (`~/.claude/blocklist.txt`) - prefix match:
```
git add, git commit, git status, ...
ls, cd, cat, echo, mkdir, rm, ...
find, grep, rg, tree, awk, sed, ...
```

**Also filtered:**
- Commands containing secrets (API keys, tokens)
- Multi-line scripts (≥3 lines)

Edit blocklist anytime. Run `make history` to rebuild.

## Commands

```bash
make install             # install or upgrade
make install FORCE=true  # also update blocklist
make bind                # set up ctrl+g keybinding
make status              # show what's installed
make history             # rebuild from last 30 days
make history-all         # rebuild from all time
make uninstall           # remove everything
```

## Import Existing History

Backfill from existing Claude Code sessions:

```bash
make history      # clears and rebuilds from last 30 days
make history-all  # clears and rebuilds from all time
```

Scans `~/.claude/projects/*/agent-*.jsonl`, applies filters, writes to history.

## Files

| Location | Purpose |
|----------|---------|
| `~/.claude/hooks/capture-cmd.py` | Hook script |
| `~/.claude/shell/fzc.zsh` | Shell function |
| `~/.claude/blocklist.txt` | Commands to ignore |
| `~/.claude/settings.json` | Hook registration |
| `~/.claude_cmd_history` | Captured commands |

## Requirements

- Claude Code
- fzf
- Python 3
- zsh
