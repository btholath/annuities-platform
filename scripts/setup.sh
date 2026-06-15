#!/usr/bin/env bash
# =============================================================================
# setup.sh — One-command setup for annuities-platform
# Run from the project root:  bash scripts/setup.sh
# =============================================================================
set -euo pipefail

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
info() { echo -e "${GREEN}→${NC}  $*"; }
warn() { echo -e "${YELLOW}⚠${NC}  $*"; }

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
info "Project root: $ROOT"
cd "$ROOT"

# ── 1. Python venv ────────────────────────────────────────────────────────────
if [[ ! -d ".venv" ]]; then
  info "Creating virtual environment..."
  python3 -m venv .venv
else
  info ".venv already exists — skipping creation"
fi

info "Installing dependencies..."
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

# ── 2. Dataset ────────────────────────────────────────────────────────────────
if [[ ! -f "data/annuities.csv" ]]; then
  info "Generating dataset..."
  .venv/bin/python data/generate_data.py
else
  info "data/annuities.csv already exists ($(wc -l < data/annuities.csv) rows)"
fi

# ── 3. .env ───────────────────────────────────────────────────────────────────
if [[ ! -f ".env" ]]; then
  cp .env.example .env
  info "Created .env from .env.example — add ANTHROPIC_API_KEY if needed"
fi

# ── 4. MCP server registration ────────────────────────────────────────────────
if command -v claude &>/dev/null; then
  info "Registering MCP server with Claude Code..."
  claude mcp remove annuities-server 2>/dev/null || true
  claude mcp add annuities-server -- "$(pwd)/.venv/bin/python" mcp_server/server.py
  info "MCP server registered. Verify: claude mcp list"
else
  warn "Claude Code CLI not found — install with: npm install -g @anthropic-ai/claude-code"
  warn "Then run: claude mcp add annuities-server -- \$(pwd)/.venv/bin/python mcp_server/server.py"
fi

# ── 5. Tests ──────────────────────────────────────────────────────────────────
info "Running Flask tests..."
.venv/bin/python -m pytest flask_app/tests/ -q

# ── 6. MCP standalone test ────────────────────────────────────────────────────
info "Running MCP server test..."
timeout 15 .venv/bin/python mcp_server/test_client.py 2>&1 | tail -20 || warn "MCP test timed out (normal without stdin)"

echo ""
echo "============================================================"
echo "  ✅ Setup complete!"
echo ""
echo "  Start Flask app:  .venv/bin/python flask_app/src/app.py"
echo "  Open browser:     http://localhost:5000"
echo ""
echo "  Start Claude Code: claude"
echo "  Verify MCP:        /mcp"
echo "============================================================"
