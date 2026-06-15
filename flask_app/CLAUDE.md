# flask_app/ — CLAUDE.md
<!-- Inherits all rules from root CLAUDE.md -->

## Flask-Specific Rules
- Use `create_app()` factory pattern — never call `Flask(__name__)` at module level
- DATA_FILE path: always resolve from `Path(__file__).parent` chain up to `data/`
- Templates extend `layout.html` using `{% extends "layout.html" %}`
- JSON API routes prefixed `/api/` — return `jsonify()` always
- 404 on missing client — use `abort(404)` not a redirect

## Routes
| Route | Function | Template |
|---|---|---|
| GET / | index() | index.html |
| GET /clients | clients() | clients.html |
| GET /client/<id> | client_detail() | client.html |
| GET /search | search() | search.html |
| GET /api/portfolio | api_portfolio() | JSON |
| GET /api/client/<id> | api_client() | JSON |
| GET /api/clients | api_clients() | JSON |

## Test Rule
Run: `python -m pytest flask_app/tests/ -v` from project root.
All 38 tests must pass before any commit.
