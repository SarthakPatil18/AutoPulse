"""
Real Model Context Protocol (MCP) Multi-Server Client Hub & Wire Inspector.

Maintains persistent `stdio_client` + `ClientSession` connections per event loop across:
  1. `plant-mes`        — Synapse Auto MCP server (or Hosted `@2ndbrainlabs-ai/synapse-mcp`)
  2. `warranty-qms`     — Synapse Auto MCP server (or Hosted `@2ndbrainlabs-ai/synapse-mcp`)
  3. `warranty-custom`  — Synapse Custom Mode guarded workflow server (`execute_containment_workflow_server.py`)

Hot-reloads cleanly on `synapse build --discover` so newly discovered tools become callable
in milliseconds without restarting the Copilot server.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time
from contextlib import AsyncExitStack
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT_DIR = Path(__file__).resolve().parent.parent
PLANT_MES_DIR = ROOT_DIR / "systems" / "plant-mes"
WARRANTY_QMS_DIR = ROOT_DIR / "systems" / "warranty-qms"


def latest_synapse_auto_server(service_dir: Path) -> Path:
    """
    Pick the highest generation `synapse_auto_server[_N].py` emitted by `synapse build --local --auto`.
    `synapse build --discover` writes `synapse_auto_server_2.py`, `_3.py`, etc.
    """
    candidates = list(service_dir.glob("synapse_auto_server*.py"))
    if not candidates:
        raise FileNotFoundError(f"No synapse_auto_server*.py found in {service_dir}")

    def gen_num(p: Path) -> int:
        m = re.match(r"^synapse_auto_server_(\d+)\.py$", p.name)
        if m:
            return int(m.group(1))
        if p.name == "synapse_auto_server.py":
            return 1
        return 0

    candidates.sort(key=gen_num, reverse=True)
    return candidates[0]


class MCPHub:
    def __init__(self) -> None:
        self.plant_mes_url = os.environ.get("PLANT_MES_URL", "http://127.0.0.1:8201")
        self.warranty_qms_url = os.environ.get("WARRANTY_QMS_URL", "http://127.0.0.1:8202")
        self.wire_log: list[dict[str, Any]] = []
        self._rpc_counter = 100
        self._tool_cache: list[dict[str, Any]] = []
        self._stack: AsyncExitStack | None = None
        self._sessions: dict[str, tuple[ClientSession, dict[str, Any]]] = {}
        self._bound_loop: asyncio.AbstractEventLoop | None = None
        self._bound_mes_artifact: str | None = None
        self._lock = asyncio.Lock()

    def _next_rpc_id(self) -> int:
        self._rpc_counter += 1
        return self._rpc_counter

    def _redact_wire_value(self, value: Any) -> Any:
        """Keep JSON-RPC frames inspectable without publishing a usable containment token."""
        if isinstance(value, dict):
            redacted: dict[str, Any] = {}
            for key, item in value.items():
                if key == "approval_token" and isinstance(item, str) and item.startswith("APPR-"):
                    redacted[key] = "[withheld-until-operator-approval]"
                else:
                    redacted[key] = self._redact_wire_value(item)
            return redacted
        if isinstance(value, list):
            return [self._redact_wire_value(item) for item in value]
        return value

    def _record_wire(
        self,
        server_id: str,
        server_artifact: str,
        method: str,
        params: dict[str, Any],
        result: Any,
        latency_ms: float,
        ok: bool = True,
    ) -> dict[str, Any]:
        rpc_id = self._next_rpc_id()
        event = {
            "rpc_id": rpc_id,
            "timestamp_utc": datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3] + "Z",
            "server_id": server_id,
            "server_artifact": server_artifact,
            "method": method,
            "ok": ok,
            "latency_ms": round(latency_ms, 1),
            "request_frame": {
                "jsonrpc": "2.0",
                "id": rpc_id,
                "method": method,
                "params": self._redact_wire_value(params),
            },
            "response_frame": {
                "jsonrpc": "2.0",
                "id": rpc_id,
                "result": self._redact_wire_value(result),
            },
        }
        self.wire_log.append(event)
        if len(self.wire_log) > 250:
            self.wire_log = self.wire_log[-250:]
        return event

    def get_server_specs(self) -> list[dict[str, Any]]:
        """Build stdio connection specs for all 3 Synapse MCP servers (Hosted or Local)."""
        self.plant_mes_url = os.environ.get("PLANT_MES_URL", self.plant_mes_url)
        self.warranty_qms_url = os.environ.get("WARRANTY_QMS_URL", self.warranty_qms_url)

        synapse_key = os.environ.get("SYNAPSE_API_KEY", "").strip()
        mes_hosted_id = os.environ.get("PLANT_MES_SYNAPSE_SERVER_ID", "").strip()
        qms_hosted_id = os.environ.get("WARRANTY_QMS_SYNAPSE_SERVER_ID", "").strip()

        specs: list[dict[str, Any]] = []

        if synapse_key and mes_hosted_id:
            specs.append(
                {
                    "server_id": "plant-mes",
                    "mode": "Synapse Hosted Auto",
                    "artifact": f"@2ndbrainlabs-ai/synapse-mcp ({mes_hosted_id[:8]}…)",
                    "params": StdioServerParameters(
                        command="npx",
                        args=["-y", "@2ndbrainlabs-ai/synapse-mcp"],
                        env={
                            **os.environ,
                            "SYNAPSE_API_KEY": synapse_key,
                            "SYNAPSE_SERVER_ID": mes_hosted_id,
                            "ENDPOINT_BASE_URL": self.plant_mes_url,
                        },
                    ),
                }
            )
        else:
            mes_file = latest_synapse_auto_server(PLANT_MES_DIR)
            specs.append(
                {
                    "server_id": "plant-mes",
                    "mode": "Synapse Auto (v2)",
                    "artifact": f"systems/plant-mes/{mes_file.name}",
                    "mtime": mes_file.stat().st_mtime_ns,
                    "params": StdioServerParameters(
                        command=sys.executable,
                        args=[str(mes_file)],
                        env={
                            **os.environ,
                            "ENDPOINT_BASE_URL": self.plant_mes_url,
                        },
                    ),
                }
            )

        if synapse_key and qms_hosted_id:
            specs.append(
                {
                    "server_id": "warranty-qms",
                    "mode": "Synapse Hosted Auto",
                    "artifact": f"@2ndbrainlabs-ai/synapse-mcp ({qms_hosted_id[:8]}…)",
                    "params": StdioServerParameters(
                        command="npx",
                        args=["-y", "@2ndbrainlabs-ai/synapse-mcp"],
                        env={
                            **os.environ,
                            "SYNAPSE_API_KEY": synapse_key,
                            "SYNAPSE_SERVER_ID": qms_hosted_id,
                            "ENDPOINT_BASE_URL": self.warranty_qms_url,
                        },
                    ),
                }
            )
        else:
            qms_file = latest_synapse_auto_server(WARRANTY_QMS_DIR)
            specs.append(
                {
                    "server_id": "warranty-qms",
                    "mode": "Synapse Auto (v2)",
                    "artifact": f"systems/warranty-qms/{qms_file.name}",
                    "params": StdioServerParameters(
                        command=sys.executable,
                        args=[str(qms_file)],
                        env={
                            **os.environ,
                            "ENDPOINT_BASE_URL": self.warranty_qms_url,
                        },
                    ),
                }
            )

        custom_file = WARRANTY_QMS_DIR / "execute_containment_workflow_server.py"
        specs.append(
            {
                "server_id": "warranty-custom",
                "mode": "Synapse Custom (v2 Composed)",
                "artifact": "systems/warranty-qms/execute_containment_workflow_server.py",
                "params": StdioServerParameters(
                    command=sys.executable,
                    args=[str(custom_file)],
                    env={
                        **os.environ,
                        "WARRANTY_QMS_DB": str(WARRANTY_QMS_DIR / "warranty_qms.db"),
                    },
                ),
            }
        )
        return specs

    async def close(self) -> None:
        if self._stack is not None:
            try:
                await self._stack.aclose()
            except Exception:
                pass
        self._stack = None
        self._sessions.clear()
        self._tool_cache.clear()
        self._bound_loop = None
        self._bound_mes_artifact = None

    async def _ensure_connected(self, force_reload: bool = False) -> None:
        current_loop = asyncio.get_running_loop()
        specs = self.get_server_specs()
        mes_sig = f"{specs[0]['artifact']}:{specs[0].get('mtime', 0)}"

        needs_reconnect = (
            force_reload
            or self._stack is None
            or self._bound_loop is not current_loop
            or self._bound_mes_artifact != mes_sig
        )
        if not needs_reconnect:
            return

        if self._bound_loop is current_loop and self._stack is not None:
            await self.close()
        else:
            # Different loop (e.g. across pytest functions): drop stale refs safely
            self._stack = None
            self._sessions.clear()
            self._tool_cache.clear()

        stack = AsyncExitStack()
        sessions: dict[str, tuple[ClientSession, dict[str, Any]]] = {}
        for spec in specs:
            read_stream, write_stream = await stack.enter_async_context(stdio_client(spec["params"]))
            session = await stack.enter_async_context(ClientSession(read_stream, write_stream))
            await session.initialize()
            sessions[spec["server_id"]] = (session, spec)

        self._stack = stack
        self._sessions = sessions
        self._bound_loop = current_loop
        self._bound_mes_artifact = mes_sig

    async def reload(self) -> list[dict[str, Any]]:
        """Force hot-reload of MCP stdio subprocesses (used right after `synapse build --discover`)."""
        async with self._lock:
            await self._ensure_connected(force_reload=True)
            return await self._list_from_active_sessions(record_wire=True)

    async def _list_from_active_sessions(self, record_wire: bool = True) -> list[dict[str, Any]]:
        discovered: list[dict[str, Any]] = []
        for server_id, (session, spec) in self._sessions.items():
            t0 = time.perf_counter()
            res = await session.list_tools()
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            tool_summaries = []
            for t in res.tools:
                entry = {
                    "name": t.name,
                    "description": t.description or "",
                    "input_schema": t.inputSchema,
                    "server_id": server_id,
                    "mode": spec["mode"],
                    "artifact": spec["artifact"],
                }
                discovered.append(entry)
                tool_summaries.append({"name": t.name, "description": t.description})
            if record_wire:
                self._record_wire(
                    server_id=server_id,
                    server_artifact=spec["artifact"],
                    method="tools/list",
                    params={},
                    result={"tools": tool_summaries},
                    latency_ms=elapsed_ms,
                )
        self._tool_cache = discovered
        return discovered

    async def discover_tools(self, record_wire: bool = True) -> list[dict[str, Any]]:
        """Query `tools/list` over persistent MCP stdio sessions across all Synapse MCP servers."""
        async with self._lock:
            await self._ensure_connected(force_reload=False)
            return await self._list_from_active_sessions(record_wire=record_wire)

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        """
        Execute `tools/call` over real MCP stdio on whichever Synapse MCP server owns `tool_name`.
        Returns `(parsed_json_result, wire_event)`.
        """
        async with self._lock:
            await self._ensure_connected(force_reload=False)
            if not self._tool_cache:
                await self._list_from_active_sessions(record_wire=False)

            target_tool = next((t for t in self._tool_cache if t["name"] == tool_name), None)
            if not target_tool:
                await self._ensure_connected(force_reload=True)
                await self._list_from_active_sessions(record_wire=True)
                target_tool = next((t for t in self._tool_cache if t["name"] == tool_name), None)
                if not target_tool:
                    raise ValueError(f"Tool '{tool_name}' is not exposed on any connected Synapse MCP server.")

            session, spec = self._sessions[target_tool["server_id"]]
            t0 = time.perf_counter()
            call_res = await session.call_tool(tool_name, arguments=arguments)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0

            raw_text = ""
            if call_res.content:
                chunks = [getattr(c, "text", "") for c in call_res.content]
                raw_text = "\n".join(c for c in chunks if c)

            try:
                parsed: Any = json.loads(raw_text) if raw_text else {}
            except json.JSONDecodeError:
                parsed = {"raw_output": raw_text, "is_error": bool(call_res.isError)}

            ok = not bool(call_res.isError)
            wire_evt = self._record_wire(
                server_id=spec["server_id"],
                server_artifact=spec["artifact"],
                method="tools/call",
                params={"name": tool_name, "arguments": arguments},
                result=parsed,
                latency_ms=elapsed_ms,
                ok=ok,
            )
            if not ok:
                return {"error": True, "detail": parsed}, wire_evt
            return parsed, wire_evt
