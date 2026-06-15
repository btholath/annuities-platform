# mcp_server/ — CLAUDE.md
<!-- Inherits all rules from root CLAUDE.md -->

## MCP-Specific Rules
- Max 7 tools total — more degrades tool-selection reliability
- Never use print() in server.py — stdout is reserved for JSON-RPC protocol
- Log to stderr only: import sys; print("...", file=sys.stderr)
- Tool descriptions must be specific and action-oriented (tool selection depends on them)
- Return structured error dicts, not raised exceptions, from tools

## Prompt Templates
Adding a new prompt template requires:
  1. mkdir templates/<name>/
  2. Create config.yaml + template.md
  3. Add @mcp.prompt("<name>") wrapper in server.py
No other changes needed.

## How Claude Code Connects
```
claude mcp add annuities-server -- "$(pwd)/.venv/bin/python" mcp_server/server.py
```
Run from project root. The .venv must be at project root level.

## Test
python mcp_server/test_client.py   # standalone — no Claude Code needed
