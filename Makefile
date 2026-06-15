# =============================================================================
# Makefile — annuities-platform
# Run any target from the project root: make <target>
# =============================================================================

PYTHON  := .venv/bin/python
PIP     := .venv/bin/pip
PYTEST  := .venv/bin/python -m pytest

.PHONY: setup install data flask test mcp-test mcp-add clean help

## One-shot first-time setup (venv + deps + data + MCP registration)
setup:
	bash scripts/setup.sh

## Install / update Python dependencies
install:
	$(PIP) install -q -r requirements.txt

## Regenerate the 500-row annuities dataset
data:
	$(PYTHON) data/generate_data.py

## Start the Flask web app (http://localhost:5000)
flask:
	$(PYTHON) flask_app/src/app.py

## Run all 38 Flask tests
test:
	$(PYTEST) flask_app/tests/ -v

## Run the MCP server standalone test (no Claude Code needed)
mcp-test:
	$(PYTHON) mcp_server/test_client.py

## Register / re-register the MCP server with Claude Code CLI
mcp-add:
	claude mcp remove annuities-server 2>/dev/null || true
	claude mcp add annuities-server -- "$$(pwd)/.venv/bin/python" mcp_server/server.py
	claude mcp list

## Remove venv and cached files
clean:
	rm -rf .venv __pycache__ flask_app/src/__pycache__ mcp_server/__pycache__ \
	       flask_app/tests/__pycache__ .pytest_cache

## Show available targets
help:
	@grep -E '^## ' Makefile | sed 's/## //'
