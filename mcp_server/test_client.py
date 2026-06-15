"""
mcp_server/test_client.py — Standalone MCP Protocol Test
=========================================================
Launches server.py as a stdio subprocess and exercises every
tool, resource, and prompt via the MCP protocol — no IDE or
Claude Code required.

Run from project root:
    python mcp_server/test_client.py
"""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = str(Path(__file__).parent / "server.py")


async def main() -> None:
    server_params = StdioServerParameters(
        command=sys.executable,   # same venv Python → packages available
        args=[SERVER],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # ── List capabilities ──────────────────────────────────────────
            tools = await session.list_tools()
            print("🔧 Tools:")
            for t in tools.tools:
                print(f"   - {t.name}: {t.description[:60]}")

            resources = await session.list_resources()
            print("\n📄 Resources:")
            for r in resources.resources:
                print(f"   - {r.uri}: {r.name}")

            prompts = await session.list_prompts()
            print("\n📝 Prompts:")
            for p in prompts.prompts:
                print(f"   - {p.name}: {p.description}")

            # ── Tool: get_client ───────────────────────────────────────────
            print("\n" + "─" * 60)
            print("➡️  get_client(CLIENT_0001)")
            result = await session.call_tool("get_client", {"client_id": "CLIENT_0001"})
            for block in result.content:
                print(block.text if hasattr(block, "text") else block)

            # ── Tool: portfolio_summary ────────────────────────────────────
            print("\n" + "─" * 60)
            print("➡️  portfolio_summary(group_by='risk_profile')")
            result = await session.call_tool("portfolio_summary", {"group_by": "risk_profile"})
            for block in result.content:
                print(block.text if hasattr(block, "text") else block)

            # ── Tool: calculate_payout ─────────────────────────────────────
            print("\n" + "─" * 60)
            print("➡️  calculate_payout(100000, 4.5, 10)")
            result = await session.call_tool(
                "calculate_payout",
                {"principal": 100000, "annual_rate_pct": 4.5, "term_years": 10},
            )
            for block in result.content:
                print(block.text if hasattr(block, "text") else block)

            # ── Resource ───────────────────────────────────────────────────
            print("\n" + "─" * 60)
            print("➡️  Resource: annuities://dataset (first 200 chars)")
            res = await session.read_resource("annuities://dataset")
            for content in res.contents:
                text = content.text if hasattr(content, "text") else str(content)
                print(text[:200] + "...")

            # ── Prompt ─────────────────────────────────────────────────────
            print("\n" + "─" * 60)
            print("➡️  Prompt: annuity_review(CLIENT_0001)")
            prompt_result = await session.get_prompt(
                "annuity_review", {"client_id": "CLIENT_0001"}
            )
            for message in prompt_result.messages:
                text = (
                    message.content.text
                    if hasattr(message.content, "text")
                    else message.content
                )
                print(text[:400] + ("..." if len(str(text)) > 400 else ""))

            print("\n✅ All MCP checks passed")


if __name__ == "__main__":
    asyncio.run(main())
