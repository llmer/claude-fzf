DEST     := $(HOME)/.claude
SRC      := dot-claude
HISTORY  := $(HOME)/.claude_cmd_history

.PHONY: help install uninstall status history history-all bind

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

install: ## Install claude-fzf
	@mkdir -p $(DEST)/hooks $(DEST)/shell
	@$(call install_file,$(SRC)/hooks/capture-cmd.py,$(DEST)/hooks/capture-cmd.py,hook)
	@chmod +x $(DEST)/hooks/capture-cmd.py
	@$(call install_file,$(SRC)/shell/fzc.zsh,$(DEST)/shell/fzc.zsh,shell function)
	@if [ "$(FORCE)" = "true" ] || [ ! -f $(DEST)/blocklist.txt ]; then \
		install -m 600 $(SRC)/blocklist.txt $(DEST)/ && echo "Installing blocklist"; \
	else \
		echo "Blocklist exists, skipping (use FORCE=true to overwrite)"; \
	fi
	@python3 bin/manage-settings.py install
	@echo ""
	@echo "Add to ~/.zshrc:  source $(DEST)/shell/fzc.zsh"

uninstall: ## Remove claude-fzf
	@rm -f $(DEST)/hooks/capture-cmd.py $(DEST)/shell/fzc.zsh
	@python3 bin/manage-settings.py uninstall
	@echo "Done. Remove 'source ~/.claude/shell/fzc.zsh' from ~/.zshrc"

status: ## Show installation status
	@echo "Hook:      $$([ -f $(DEST)/hooks/capture-cmd.py ] && echo installed || echo 'not installed')"
	@echo "Shell:     $$([ -f $(DEST)/shell/fzc.zsh ] && echo installed || echo 'not installed')"
	@echo "Blocklist: $$([ -f $(DEST)/blocklist.txt ] && echo installed || echo 'not installed')"
	@echo "Function:  $$(zsh -c 'type fzc' >/dev/null 2>&1 && echo loaded || echo 'not loaded')"
	@echo "History:   $$([ -f $(HISTORY) ] && echo "$$(wc -l < $(HISTORY) | tr -d ' ') commands" || echo empty)"

history: ## Rebuild history from last 30 days
	@rm -f $(HISTORY)
	@python3 bin/import-history.py --days 30

history-all: ## Rebuild history from all time
	@rm -f $(HISTORY)
	@python3 bin/import-history.py --all

bind: ## Set up ctrl+g keybinding for claude history
	@grep -q "bindkey '\\^G' fzc-widget" ~/.zshrc 2>/dev/null && \
		echo "Binding already exists in ~/.zshrc" || \
		(echo "bindkey '^G' fzc-widget" >> ~/.zshrc && echo "Added ctrl+g binding to ~/.zshrc")
	@echo "Run: source ~/.zshrc"

define install_file
	@[ -f $(2) ] && echo "Upgrading $(3)" || echo "Installing $(3)"
	@rm -f $(2) 2>/dev/null || true
	@install -m 600 $(1) $(2)
endef
