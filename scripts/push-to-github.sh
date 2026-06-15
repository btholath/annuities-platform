#!/usr/bin/env bash
# =============================================================================
# push-to-github.sh — Create GitHub repo and push annuities-platform
#
# Usage (run from project root):
#   bash scripts/push-to-github.sh [REPO_NAME] [GITHUB_USER]
#
# Examples:
#   bash scripts/push-to-github.sh
#   bash scripts/push-to-github.sh annuities-platform
#   bash scripts/push-to-github.sh annuities-platform btholath
#
# Prerequisites:
#   - git          → sudo apt-get install git
#   - gh CLI       → https://cli.github.com  then: gh auth login
#   - Authenticated: gh auth status
# =============================================================================

set -euo pipefail

# ── Colours ───────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'

info()  { echo -e "${GREEN}→${NC}  $*"; }
warn()  { echo -e "${YELLOW}⚠${NC}  $*"; }
error() { echo -e "${RED}✗${NC}  $*" >&2; }
step()  { echo -e "\n${CYAN}${BOLD}▸ $*${NC}"; }
ok()    { echo -e "${GREEN}✔${NC}  $*"; }

# ── Configuration ─────────────────────────────────────────────────────────────
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_NAME="${1:-annuities-platform}"
DEFAULT_BRANCH="main"

# Auto-detect GitHub user from gh CLI if not supplied
if [[ -n "${2:-}" ]]; then
  GITHUB_USER="$2"
else
  GITHUB_USER="$(gh api user --jq '.login' 2>/dev/null || echo "")"
  if [[ -z "$GITHUB_USER" ]]; then
    error "Could not detect GitHub user. Run: gh auth login"
    exit 1
  fi
fi

REMOTE_URL="https://github.com/${GITHUB_USER}/${REPO_NAME}.git"

REPO_DESCRIPTION="Retirement Services & Annuities platform — Flask web UI (RetireWise) + FastMCP server wired into Claude Code. Built as a CCAF study lab covering Domains 1–5: agentic architecture, MCP integration, Claude Code workflows, prompt engineering, and context management."

TOPICS=(
  python flask mcp fastmcp
  claude-code anthropic ccaf
  annuity retirement-planning fintech
  prompt-engineering agentic-ai
  wsl ubuntu vscode
)

# ── Preflight checks ──────────────────────────────────────────────────────────
step "Preflight checks"

command -v git >/dev/null 2>&1 || { error "git not found. Install: sudo apt-get install git"; exit 1; }
command -v gh  >/dev/null 2>&1 || { error "gh CLI not found. Install: https://cli.github.com"; exit 1; }

gh auth status >/dev/null 2>&1 || {
  error "GitHub CLI not authenticated. Run: gh auth login"
  exit 1
}

# Must run from the project root (contains flask_app/ and mcp_server/)
if [[ ! -d "$ROOT/flask_app" ]] || [[ ! -d "$ROOT/mcp_server" ]]; then
  error "This script must be run from the annuities-platform project root."
  error "Expected to find flask_app/ and mcp_server/ in: $ROOT"
  exit 1
fi

cd "$ROOT"
ok "Working directory : $ROOT"
ok "GitHub user       : $GITHUB_USER"
ok "Repository        : https://github.com/${GITHUB_USER}/${REPO_NAME}"

# ── Git init (idempotent) ─────────────────────────────────────────────────────
step "Git repository"

if [[ ! -d ".git" ]]; then
  git init --initial-branch="$DEFAULT_BRANCH"
  ok "Initialized new git repository"
else
  ok "Git repository already exists"
fi

# Set identity from global config
GIT_NAME="$(git config --global user.name  2>/dev/null || echo "$GITHUB_USER")"
GIT_EMAIL="$(git config --global user.email 2>/dev/null || echo "${GITHUB_USER}@users.noreply.github.com")"
git config user.name  "$GIT_NAME"
git config user.email "$GIT_EMAIL"
ok "Git identity: $GIT_NAME <$GIT_EMAIL>"

# Ensure main branch
CURRENT_BRANCH="$(git symbolic-ref --short HEAD 2>/dev/null || echo "")"
if [[ "$CURRENT_BRANCH" != "$DEFAULT_BRANCH" ]]; then
  git checkout -B "$DEFAULT_BRANCH"
  ok "Switched to branch '$DEFAULT_BRANCH'"
fi

# ── .gitignore guard ─────────────────────────────────────────────────────────
step "Verifying .gitignore"

REQUIRED_IGNORES=(
  ".env"
  ".venv/"
  "__pycache__/"
  "*.pyc"
  "*.pyo"
  ".pytest_cache/"
  "*.log"
  ".DS_Store"
)

for entry in "${REQUIRED_IGNORES[@]}"; do
  if ! grep -qxF "$entry" .gitignore 2>/dev/null; then
    echo "$entry" >> .gitignore
    info "Added '$entry' to .gitignore"
  fi
done
ok ".gitignore is clean — no secrets or venv will be committed"

# ── Commit helper ─────────────────────────────────────────────────────────────
commit_if_staged() {
  local message="$1"
  if ! git diff --cached --quiet; then
    git commit -m "$message"
    ok "Committed: $(echo "$message" | head -1)"
  else
    info "Nothing new to commit: $(echo "$message" | head -1 | cut -c1-60)"
  fi
}

# ── Commit 1: chore — project config & tooling ───────────────────────────────
step "Commit 1/6 — Project configuration & tooling"

git add \
  .gitignore \
  .env.example \
  requirements.txt \
  Makefile \
  CLAUDE.md \
  .vscode/ \
  scripts/ \
  2>/dev/null || true

commit_if_staged "chore: project configuration and tooling

- requirements.txt: Flask 3.1.2 + mcp[cli] + pydantic + pytest
- Makefile: make setup | flask | test | mcp-test | mcp-add | clean
- CLAUDE.md (root): 3-level hierarchy — root, flask_app, mcp_server
- .vscode/: launch.json (F5=Flask), mcp.json (Claude Code), settings.json
- .env.example: DATA_FILE, SECRET_KEY, ANTHROPIC_API_KEY, FLASK_DEBUG
- scripts/setup.sh: one-command venv + deps + data + MCP + tests
- .gitignore: excludes .venv, __pycache__, .env, *.pyc"

# ── Commit 2: feat — shared dataset ──────────────────────────────────────────
step "Commit 2/6 — Shared annuities dataset"

git add data/ 2>/dev/null || true

commit_if_staged "feat(data): synthetic retirement annuities dataset — 500 rows

- generate_data.py: reproducible with random.seed(42)
- 15 columns: client_id, dob, age, product_type, premium_amount,
  crediting_rate_pct, term_years, monthly_payment, surrender_charge_pct,
  rider, risk_profile, state, payment_frequency, contract_start_date,
  current_account_value
- Shared between flask_app/ and mcp_server/ — single source of truth
- Premium range: \$25k–\$500k | Rate: 2.5–6.5% | Terms: 5/7/10/15/20yr
- 5 product types, 3 risk profiles, 10 US states, 5 rider types"

# ── Commit 3: feat — Flask web app ───────────────────────────────────────────
step "Commit 3/6 — Flask web app (RetireWise UI)"

git add flask_app/ 2>/dev/null || true

commit_if_staged "feat(flask_app): RetireWise portfolio web UI

Routes:
  GET /              → dashboard: stat cards, product/risk/state breakdowns
  GET /clients       → paginated (20/page), sortable, filterable client list
  GET /client/<id>   → contract detail + suitability + payout projection
  GET /search        → multi-field search (product, risk, state, rider, premium)
  GET /api/portfolio → JSON portfolio summary (MCP-consumable)
  GET /api/client/<id>  → JSON single contract with growth_pct
  GET /api/clients   → JSON filtered list

Models:
  AnnuityContract dataclass (15 typed fields, from_csv_row factory)
  Derived properties: growth_pct, risk_color, surrender_risk_level
  build_portfolio_summary(), filter_contracts(), get_filter_options()

Tests: 38 pytest tests — HTML routes, JSON API, model properties, filters"

# ── Commit 4: feat — MCP server ───────────────────────────────────────────────
step "Commit 4/6 — FastMCP server"

git add mcp_server/ 2>/dev/null || true

commit_if_staged "feat(mcp_server): FastMCP annuities server — 5 tools, 1 resource, 3 prompts

Tools (kept to 5 — prevents LLM tool-selection overload):
  get_client(client_id)                  → full contract dict
  search_clients(product, risk, state…)  → filtered list
  portfolio_summary(group_by)            → aggregate stats
  calculate_payout(principal, rate, yrs) → amortized monthly payment
  calculate_percentage(value, pct)       → utility

Resource:  annuities://dataset → raw CSV content
Prompts:   annuity_review | client_summary | portfolio_report (YAML-driven)

Transport: stdio (JSON-RPC 2.0 over subprocess stdin/stdout)
Register:  claude mcp add annuities-server -- .venv/bin/python mcp_server/server.py
Test:      python mcp_server/test_client.py (no Claude Code required)"

# ── Commit 5: docs — README ───────────────────────────────────────────────────
step "Commit 5/6 — README"

git add README.md 2>/dev/null || true

commit_if_staged "docs: comprehensive README

- Quick start (3 commands: unzip → setup → make flask)
- Full URL reference for Flask routes
- MCP tool, resource, and prompt reference
- Claude Code integration steps (/mcp, /memory, natural-language queries)
- Complete project structure tree
- CCAF exam domain coverage table (D1–D5)
- Environment variables table
- make help reference"

# ── Commit 6: chore — push script itself ─────────────────────────────────────
step "Commit 6/6 — This push script"

git add scripts/push-to-github.sh 2>/dev/null || true

commit_if_staged "chore(scripts): add idempotent GitHub push script

- 6 Conventional Commits covering all project layers
- Auto-detects GitHub user from gh CLI auth session
- Creates GitHub repo via gh CLI if it doesn't exist
- Sets repo description and 13 topic tags
- Idempotent: safe to re-run without creating duplicate commits
- Validates flask_app/ and mcp_server/ exist before touching git"

# ── Show what will be pushed ──────────────────────────────────────────────────
step "Commit summary"
git log --oneline | head -10
echo ""
info "Total commits: $(git rev-list --count HEAD)"

# ── Create GitHub repo ────────────────────────────────────────────────────────
step "GitHub repository"

if gh repo view "${GITHUB_USER}/${REPO_NAME}" &>/dev/null; then
  ok "Repository already exists: https://github.com/${GITHUB_USER}/${REPO_NAME}"
else
  info "Creating: https://github.com/${GITHUB_USER}/${REPO_NAME}"
  gh repo create "${GITHUB_USER}/${REPO_NAME}" \
    --public \
    --description "$REPO_DESCRIPTION"
  ok "Repository created"
fi

# ── Configure remote ─────────────────────────────────────────────────────────
step "Remote configuration"

if ! git remote get-url origin &>/dev/null; then
  git remote add origin "$REMOTE_URL"
  ok "Remote 'origin' added: $REMOTE_URL"
else
  EXISTING="$(git remote get-url origin)"
  if [[ "$EXISTING" != "$REMOTE_URL" ]]; then
    git remote set-url origin "$REMOTE_URL"
    ok "Remote 'origin' updated → $REMOTE_URL"
  else
    ok "Remote 'origin' already correct"
  fi
fi

# ── Push ─────────────────────────────────────────────────────────────────────
step "Pushing to GitHub"

if git ls-remote --exit-code --heads origin "$DEFAULT_BRANCH" &>/dev/null; then
  git push origin "$DEFAULT_BRANCH"
else
  git push -u origin "$DEFAULT_BRANCH"
fi
ok "Pushed to origin/$DEFAULT_BRANCH"

# Print diff stat
echo ""
git diff --stat HEAD~$(($(git rev-list --count HEAD) - 1)) HEAD 2>/dev/null \
  | tail -1 || true

# ── Apply topics ─────────────────────────────────────────────────────────────
step "Applying repository topics"

TOPIC_ARGS=()
for topic in "${TOPICS[@]}"; do
  TOPIC_ARGS+=(--add-topic "$topic")
done

gh repo edit "${GITHUB_USER}/${REPO_NAME}" \
  --description "$REPO_DESCRIPTION" \
  "${TOPIC_ARGS[@]}" \
  && ok "Topics applied: ${TOPICS[*]}" \
  || warn "Topic update failed — check repo admin permissions"

# ── Done ─────────────────────────────────────────────────────────────────────
echo ""
echo -e "${BOLD}${GREEN}============================================================${NC}"
echo -e "${BOLD}  ✅ annuities-platform pushed to GitHub${NC}"
echo ""
echo -e "  ${CYAN}🔗 Repository:${NC}  https://github.com/${GITHUB_USER}/${REPO_NAME}"
echo -e "  ${CYAN}📋 Commits:${NC}     $(git rev-list --count HEAD)"
echo -e "  ${CYAN}🌿 Branch:${NC}      $DEFAULT_BRANCH"
echo ""
echo -e "  ${CYAN}Next steps:${NC}"
echo -e "    • Add ANTHROPIC_API_KEY as a GitHub Actions secret"
echo -e "    • Add this to your LinkedIn / CV:"
echo -e "      github.com/${GITHUB_USER}/${REPO_NAME}"
echo -e "    • Share the repo URL when applying for CCAF certification"
echo -e "${BOLD}${GREEN}============================================================${NC}"
