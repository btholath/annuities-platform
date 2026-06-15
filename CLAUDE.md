# annuities-platform — CLAUDE.md
<!-- Root context: applies to ALL subfolders -->

## What This Project Is
A combined monorepo containing:
- `flask_app/`   — RetireWise web UI (Flask, port 5000)
- `mcp_server/`  — FastMCP server wired into Claude Code (stdio)
- `data/`        — Shared annuities.csv dataset (500 rows, synthetic)

## Dataset
File: `data/annuities.csv`
Columns: client_id, date_of_birth, age, product_type, premium_amount,
  crediting_rate_pct, term_years, monthly_payment, surrender_charge_pct,
  rider, risk_profile, state, payment_frequency, contract_start_date,
  current_account_value

## Tech Stack
- Python 3.11+  (one shared .venv at project root)
- Flask 3.1.2   (flask_app/)
- mcp[cli]      (mcp_server/)
- pyyaml, pydantic, pandas, pytest

## Coding Rules (apply everywhere)
- Type hints on all functions
- Module-level docstrings on every .py file
- Never hard-code paths — always use Path(__file__).parent
- Never commit .env files or API keys
- All CSV numeric values are strings — always cast explicitly

## Run Commands
```bash
# Flask web app
python flask_app/src/app.py              # → http://localhost:5000

# MCP server (standalone test)
python mcp_server/test_client.py

# Tests
python -m pytest flask_app/tests/ -v

# Regenerate dataset
python data/generate_data.py
```

## Subproject Contexts
flask_app/CLAUDE.md    — Flask-specific rules
mcp_server/CLAUDE.md   — MCP-specific rules
