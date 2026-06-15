## How to use it

**One-time: authenticate the GitHub CLI** (if not already done):

```bash
gh auth login
# Choose: GitHub.com → HTTPS → authenticate with browser
```

**Then run the script:**

```bash
cd ~/annuities-platform
bash scripts/push-to-github.sh
```

That's it. It auto-detects your GitHub username from `gh auth`, so no arguments needed. You can also pass them explicitly:

```bash
bash scripts/push-to-github.sh annuities-platform btholath
```

---

## What the script does — in order

```
Step 1  Preflight    → verifies git + gh CLI installed and authenticated
Step 2  Git init     → idempotent: skips if .git already exists
Step 3  .gitignore   → ensures .venv/, .env, __pycache__ are never committed
Step 4  6 commits    → one per logical layer (see below)
Step 5  GitHub repo  → creates via gh CLI if it doesn't exist; skips if it does
Step 6  Remote       → sets or updates origin URL
Step 7  Push         → git push -u on new branch, plain push if branch exists
Step 8  Topics       → applies 13 topic tags to the repo
```

**The 6 Conventional Commits:**

| #   | Message                            | What's staged                                                                                             |
| --- | ---------------------------------- | --------------------------------------------------------------------------------------------------------- |
| 1   | `chore:` project config & tooling  | `.gitignore`, `.env.example`, `requirements.txt`, `Makefile`, `CLAUDE.md`, `.vscode/`, `scripts/setup.sh` |
| 2   | `feat(data):` dataset              | `data/annuities.csv` + `generate_data.py`                                                                 |
| 3   | `feat(flask_app):` RetireWise UI   | All of `flask_app/` — models, views, templates, tests                                                     |
| 4   | `feat(mcp_server):` FastMCP server | All of `mcp_server/` — server, templates, test client                                                     |
| 5   | `docs:` README                     | `README.md`                                                                                               |
| 6   | `chore(scripts):` push script      | `scripts/push-to-github.sh`                                                                               |

The script is **idempotent** — run it again after adding new files and it will only commit what changed, skip what's already committed, and push cleanly.
