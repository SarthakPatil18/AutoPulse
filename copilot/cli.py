"""
Terminal CLI interface for AutoPulse Cross-System Copilot.

Usage:
  python -m copilot.cli ask "Which OEM shipments received LOT-2026-884 and have warranty claims?"
  python -m copilot.cli demo
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys

from .agent import AutoPulseAgent
from .discover_manager import reset_demo_environment, run_live_discover
from .mcp_hub import MCPHub


async def _run_ask(question: str, auto_approve: bool = False) -> int:
    hub = MCPHub()
    agent = AutoPulseAgent(hub=hub)
    res = await agent.ask(question)
    print("\n" + "=" * 78)
    print(f"QUESTION: {question}")
    print(f"ENGINE:   {res['engine']} · {res['elapsed_ms']} ms · Systems: {res['systems_combined']}")
    print("-" * 78)
    for tc in res["tool_calls"]:
        print(f"  [MCP {tc['server_id']}] {tc['tool_name']}({json.dumps(tc['arguments'])}) -> {tc['latency_ms']} ms")
    print("-" * 78)
    print(res["answer_markdown"])

    if res.get("pending_approval") and auto_approve:
        ap_id = res["pending_approval"]["approval_id"]
        print("\n[Operator Confirmation Gate] Auto-approving confirm=True in demo mode...")
        commit = await agent.approve_pending_containment(ap_id)
        print(commit["answer_markdown"])
    print("=" * 78 + "\n")
    return 0


async def _run_full_demo() -> int:
    hub = MCPHub()
    print("↺ Resetting demo environment to baseline (4 MES tools + 4 QMS Auto + 1 Custom)...")
    await reset_demo_environment(hub)

    await _run_ask(
        "Viton brake-caliper seal batch LOT-2026-884 failed thermal QA in Hyderabad. "
        "Which OEM shipments received it, have dealers filed warranty claims, and what is our SLA risk?"
    )
    await _run_ask(
        "Prioritize exposed OEM shipments by dock cutover & safety SLA, verify clean stock in Hyderabad/Pune, "
        "and stage a dry-run containment hold.",
        auto_approve=True,
    )

    print("🔬 Running live `synapse build --discover` after shipping hot_swap_routes.py...")
    disc = await run_live_discover(hub)
    print(f"  Before tools: {disc['before_tools']}")
    print(f"  After tools:  {disc['after_tools']} (Added: {disc['added_tools']} in {disc['build_duration_ms']} ms)")

    await _run_ask(
        "Hot-swap active production cell LINE-HYD-02 off contaminated lot LOT-2026-884 onto certified clean stock!"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AutoPulse Cross-System MCP Copilot CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    ask_p = sub.add_parser("ask", help="Ask a cross-system question via Synapse MCP")
    ask_p.add_argument("question", type=str)
    ask_p.add_argument("--approve", action="store_true", help="Confirm staged QMS containment")

    sub.add_parser("demo", help="Run the complete 4-step Track 3 walkthrough end-to-end")

    args = parser.parse_args()
    if args.cmd == "ask":
        return asyncio.run(_run_ask(args.question, auto_approve=args.approve))
    if args.cmd == "demo":
        return asyncio.run(_run_full_demo())
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
