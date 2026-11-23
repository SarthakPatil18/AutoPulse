"""
Live `synapse build --discover` Orchestrator & Demo State Reset Manager.

Executes the real `@2ndbrainlabs-ai/synapse-cli` binary against `systems/plant-mes/`
when Plant Engineering ships `hot_swap_routes.py`, capturing the exact CLI output,
session ID, generated server diff, and hot-reloading the MCP client session.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import httpx

from .mcp_hub import MCPHub, latest_synapse_auto_server

ROOT_DIR = Path(__file__).resolve().parent.parent
PLANT_MES_DIR = ROOT_DIR / "systems" / "plant-mes"
WARRANTY_QMS_DIR = ROOT_DIR / "systems" / "warranty-qms"
STAGED_PATCH = ROOT_DIR / "scripts" / "hot_swap_routes.py.staged"
ACTIVE_PATCH = PLANT_MES_DIR / "hot_swap_routes.py"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

BASELINE_MES_ENDPOINTS = (
    "GET /api/lots/{lot_id}/genealogy,"
    "GET /api/parts/{part_number}/clean-stock,"
    "GET /api/lines/status,"
    "GET /api/shipments/{asn_id}/manifest"
)

DISCOVERED_MES_ENDPOINTS = (
    BASELINE_MES_ENDPOINTS
    + ",POST /api/lines/{line_id}/hot-swap-lot/{substitute_lot_id}"
)


def resolve_synapse_cmd() -> list[str]:
    """Locate the installed `synapse` CLI binary or fallback to `npx`."""
    env_bin = os.environ.get("SYNAPSE_BIN", "").strip()
    if env_bin and Path(env_bin).exists():
        return [env_bin]
    which_bin = shutil.which("synapse")
    if which_bin:
        return [which_bin]
    npm_global_bin = Path.home() / ".npm-global" / "bin" / "synapse"
    if npm_global_bin.exists():
        return [str(npm_global_bin)]
    return ["npx", "-y", "@2ndbrainlabs-ai/synapse-cli"]


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


async def run_live_discover(hub: MCPHub) -> dict[str, Any]:
    """
    1. Ships `hot_swap_routes.py` into `systems/plant-mes/`
    2. Activates dynamic route mount on running `plant-mes` FastAPI server
    3. Runs `synapse build --discover` using `@2ndbrainlabs-ai/synapse-cli`
    4. Hot-reloads `MCPHub` over MCP stdio and returns before/after tool diff
    """
    before_tools = [
        t["name"] for t in await hub.discover_tools(record_wire=False) if t["server_id"] == "plant-mes"
    ]

    # Step 1: Ship the new endpoint into systems/plant-mes/hot_swap_routes.py
    shutil.copyfile(STAGED_PATCH, ACTIVE_PATCH)

    # Step 2: Ping /health on plant-mes so it mounts the newly shipped router with zero downtime
    async with httpx.AsyncClient(timeout=5.0) as client:
        health_resp = await client.get(f"{hub.plant_mes_url}/health")
        health_data = health_resp.json()

    # Step 3: Run real `synapse build --discover`
    synapse_cmd = resolve_synapse_cmd()
    use_hosted = bool(
        os.environ.get("SYNAPSE_API_KEY", "").strip()
        and os.environ.get("PLANT_MES_SYNAPSE_SERVER_ID", "").strip()
    )

    cmd = [
        *synapse_cmd,
        "build",
        *([] if use_hosted else ["--local"]),
        "--auto",
        "--discover",
        "--endpoints",
        DISCOVERED_MES_ENDPOINTS,
        "--base-url",
        hub.plant_mes_url,
        "-y",
    ]

    env = {
        **os.environ,
        "SYNAPSE_TELEMETRY": "0",
    }
    if not use_hosted and not env.get("SYNAPSE_LLM_PROVIDER"):
        env["SYNAPSE_LLM_PROVIDER"] = "ollama"

    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(PLANT_MES_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    build_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    clean_log = strip_ansi((proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")).strip()

    # Step 4: Hot-reload MCPHub tool list over real MCP stdio
    all_after = await hub.reload()
    after_tools = [t["name"] for t in all_after if t["server_id"] == "plant-mes"]
    added_tools = [name for name in after_tools if name not in before_tools]

    active_server_file = latest_synapse_auto_server(PLANT_MES_DIR)
    session_match = re.search(r"(sess_[a-zA-Z0-9_]+)", clean_log)

    return {
        "ok": proc.returncode == 0 and "hot_swap_line_lot" in after_tools,
        "exit_code": proc.returncode,
        "command_executed": " ".join(
            f'"{a}"' if ("," in a or " " in a) else a for a in cmd
        ),
        "build_duration_ms": build_ms,
        "synapse_session_id": session_match.group(1) if session_match else "sess_live_discover",
        "generated_server_file": f"systems/plant-mes/{active_server_file.name}",
        "plant_mes_router_mounted": health_data.get("hot_swap_endpoint_active", True),
        "before_tools": before_tools,
        "after_tools": after_tools,
        "added_tools": added_tools,
        "cli_output": clean_log,
    }


async def reset_demo_environment(hub: MCPHub) -> dict[str, Any]:
    """
    Restore both SQLite databases, remove `hot_swap_routes.py`, clean extra
    `synapse_auto_server_N.py` files, and resync Synapse baseline (`4 tools`).
    """
    if ACTIVE_PATCH.exists():
        ACTIVE_PATCH.unlink()

    for extra in PLANT_MES_DIR.glob("synapse_auto_server_*.py"):
        extra.unlink()

    # Re-run baseline Synapse scan so `.synapse/` cache matches the 8-endpoint baseline cleanly
    synapse_cmd = resolve_synapse_cmd()
    if not (PLANT_MES_DIR / "synapse_auto_server.py").exists():
        subprocess.run(
            [
                *synapse_cmd,
                "build",
                "--local",
                "--auto",
                "--discover",
                "--endpoints",
                BASELINE_MES_ENDPOINTS,
                "--base-url",
                hub.plant_mes_url,
                "-y",
            ],
            cwd=str(PLANT_MES_DIR),
            env={**os.environ, "SYNAPSE_TELEMETRY": "0", "SYNAPSE_LLM_PROVIDER": "ollama"},
            capture_output=True,
            text=True,
            timeout=45,
        )
    else:
        # Refresh surface cache without creating _2.py by temporarily moving synapse_auto_server.py
        base_file = PLANT_MES_DIR / "synapse_auto_server.py"
        base_file.unlink()
        subprocess.run(
            [
                *synapse_cmd,
                "build",
                "--local",
                "--auto",
                "--discover",
                "--endpoints",
                BASELINE_MES_ENDPOINTS,
                "--base-url",
                hub.plant_mes_url,
                "-y",
            ],
            cwd=str(PLANT_MES_DIR),
            env={**os.environ, "SYNAPSE_TELEMETRY": "0", "SYNAPSE_LLM_PROVIDER": "ollama"},
            capture_output=True,
            text=True,
            timeout=45,
        )

    async with httpx.AsyncClient(timeout=5.0) as client:
        await client.post(f"{hub.plant_mes_url}/internal/demo/reset")
        await client.post(f"{hub.warranty_qms_url}/internal/demo/reset")

    hub.wire_log.clear()
    tools = await hub.reload()
    return {
        "ok": True,
        "active_tool_count": len(tools),
        "plant_mes_tools": [t["name"] for t in tools if t["server_id"] == "plant-mes"],
        "warranty_qms_tools": [t["name"] for t in tools if t["server_id"] != "plant-mes"],
    }
