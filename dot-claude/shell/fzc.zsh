# claude-fzf: Search Claude Code command history with fzf

CLAUDE_CMD_HISTORY="${HOME}/.claude_cmd_history"

# Reverse file (macOS compatible - tail -r, fallback to tac)
_fzc_reverse() {
    if command -v tac >/dev/null 2>&1; then
        tac "$1"
    else
        tail -r "$1"
    fi
}

# Claude history only (fast)
fzc() {
    [[ -f "$CLAUDE_CMD_HISTORY" ]] || { echo "No Claude history yet."; return 1; }
    local cmd
    cmd=$(_fzc_reverse "$CLAUDE_CMD_HISTORY" | fzf --height 40% --reverse --header "Claude History")
    [[ -n "$cmd" ]] && print -z "$cmd"
}

# Widget for ctrl+g binding
fzc-widget() {
    [[ -f "$CLAUDE_CMD_HISTORY" ]] || return
    local cmd
    cmd=$(_fzc_reverse "$CLAUDE_CMD_HISTORY" | fzf --height 40% --reverse --header "Claude History")
    [[ -n "$cmd" ]] && LBUFFER="$cmd" && RBUFFER=""
    zle reset-prompt
}
zle -N fzc-widget

# Optional: Unified history (shell + claude) - not bound by default
fzf-history-all() {
    local cmd
    cmd=$(
        cat "${HISTFILE:-$HOME/.zsh_history}" "$CLAUDE_CMD_HISTORY" 2>/dev/null | \
        sed 's/^: [0-9]*:[0-9]*;//' | \
        fzf --tac --height 40% --reverse --header "All History"
    )
    [[ -n "$cmd" ]] && print -z "$cmd"
}
