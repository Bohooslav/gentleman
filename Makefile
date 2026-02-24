VENV      := venv
PYTHON    := $(VENV)/bin/python
PIP       := $(VENV)/bin/pip
ACTIVATE  := . $(VENV)/bin/activate

.PHONY: help setup install cli slack clean reset

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

setup: $(VENV)/.installed ## Create venv and install all dependencies

$(VENV)/.installed: requirements.txt
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@touch $@

install: setup ## Alias for setup

cli: setup ## Run the CLI agent
	$(ACTIVATE) && ./gentleman

slack: setup ## Run the Slack bot (needs SLACK_BOT_TOKEN, SLACK_APP_TOKEN)
	$(ACTIVATE) && python slack_bot.py

slack-dev: setup ## Run the Slack bot with hot reload and debug logging
	$(ACTIVATE) && python run_slack_dev.py

clean: ## Remove venv and cached files
	rm -rf $(VENV) __pycache__ *.pyc

reset: clean ## Clean everything including stored memory
	rm -rf ~/.gentleman
