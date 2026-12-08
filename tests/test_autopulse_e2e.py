"""
End-to-End Verification Suite for AutoPulse (Track 3: Two Systems + Custom + Live --discover).

Verifies:
  1. Strict schema/domain isolation between `plant_mes.db` and `warranty_qms.db`
  2. Least-privilege MCP curation (withheld PLC halt, admin purge, wire credit, PII routes are absent)
  3. Cross-System Question #1 (Blast Radius joining lot genealogy + dealer warranty/TREAD + OEM SLA)
  4. Cross-System Question #2 + Guarded Custom Tool (`confirm=False` dry-run -> `confirm=True` commit -> SHA-256 idempotency)
  5. Pre-discovery capability gap when `hot_swap_line_lot` is not yet exposed
  6. Live `synapse build --discover` execution via `@2ndbrainlabs-ai/synapse-cli` (4 -> 5 tools on `plant-mes`)
  7. Immediate post-discovery agent execution of `hot_swap_line_lot` with zero line-stop
"""
from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
import pytest_asyncio

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from copilot.agent import AutoPulseAgent
from copilot.discover_manager import reset_demo_environment, run_live_discover
from copilot.mcp_hub import PLANT_MES_DIR, WARRANTY_QMS_DIR, MCPHub
from copilot.server import app, generate_incident_audit_brief


@pytest.fixture(scope="module")
def live_services():
    env = {**os.environ}
    npm_global = str(Path.home() / ".npm-global" / "bin")
    env["PATH"] = f"{npm_global}:{env.get('PATH', '')}"
    env["PLANT_MES_URL"] = "http://127.0.0.1:18101"
    env["WARRANTY_QMS_URL"] = "http://127.0.0.1:18102"
    os.environ["PLANT_MES_URL"] = "http://127.0.0.1:18101"
    os.environ["WARRANTY_QMS_URL"] = "http://127.0.0.1:18102"

    mes_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "18101"],
        cwd=str(PLANT_MES_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    qms_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "18102"],
        cwd=str(WARRANTY_QMS_DIR),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    for url in ["http://127.0.0.1:18101/health", "http://127.0.0.1:18102/health"]:
        for _ in range(40):
            try:
                r = httpx.get(url, timeout=1.0)
                if r.status_code == 200:
                    break
            except Exception:
                time.sleep(0.15)

    yield
    mes_proc.terminate()
    qms_proc.terminate()
    mes_proc.wait(timeout=5)
    qms_proc.wait(timeout=5)


@pytest_asyncio.fixture
async def mcp_hub(live_services):
    hub = MCPHub()
    yield hub
    await hub.close()


@pytest.mark.asyncio
async def test_1_strict_database_domain_isolation(mcp_hub: MCPHub):
    await reset_demo_environment(mcp_hub)

    mes_conn = sqlite3.connect(PLANT_MES_DIR / "plant_mes.db")
    mes_tables = {
        r[0] for r in mes_conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    mes_conn.close()

    qms_conn = sqlite3.connect(WARRANTY_QMS_DIR / "warranty_qms.db")
    qms_tables = {
        r[0] for r in qms_conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    qms_conn.close()

    assert "warranty_claims" not in mes_tables
    assert "oem_sla_contracts" not in mes_tables
    assert "lots" not in qms_tables
    assert "production_lines" not in qms_tables


@pytest.mark.asyncio
async def test_2_least_privilege_mcp_curation(mcp_hub: MCPHub):
    tools = await mcp_hub.discover_tools()
    tool_names = {t["name"] for t in tools}

    assert len(tools) == 9
    assert "trace_lot_genealogy" in tool_names
    assert "get_warranty_claims_by_shipment" in tool_names
    assert "execute_containment_workflow" in tool_names

    forbidden = {
        "plc_emergency_halt",
        "purge_lot_history",
        "list_operator_badge_scans",
        "raw_unguarded_quarantine",
        "raw_erp_wire_credit",
        "raw_vin_owner_pii",
        "health_check",
    }
    assert tool_names.isdisjoint(forbidden)


@pytest.mark.asyncio
async def test_3_cross_system_question_1_blast_radius(mcp_hub: MCPHub):
    agent = AutoPulseAgent(hub=mcp_hub)
    res = await agent.ask(
        "Which OEM shipments received LOT-2026-884, have dealers filed warranty claims, and what is our SLA risk?"
    )
    assert res["ok"] is True
    assert res["cross_system_join"] is True
    assert "plant-mes" in res["systems_combined"]
    assert "warranty-qms" in res["systems_combined"]
    assert "ASN-7741" in res["answer_markdown"]
    assert "ASN-7748" in res["answer_markdown"]
    assert "ASN-7752" in res["answer_markdown"]
    assert "C0045-7A" in res["answer_markdown"]
    assert "1,540" in res["answer_markdown"]


@pytest.mark.asyncio
async def test_4_cross_system_q2_confirmation_gate_and_idempotency(mcp_hub: MCPHub):
    agent = AutoPulseAgent(hub=mcp_hub)

    res = await agent.ask(
        "Prioritize exposed shipments for LOT-2026-884, verify clean stock, and stage a containment hold."
    )
    assert res["pending_approval"] is not None
    ap_id = res["pending_approval"]["approval_id"]
    assert res["pending_approval"]["preview"].get("approval_token") == "[withheld-until-operator-approval]"
    containment_calls = [tc for tc in res["tool_calls"] if tc["tool_name"] == "execute_containment_workflow"]
    assert containment_calls
    assert all(tc["arguments"].get("confirm") is False for tc in containment_calls)
    assert all("approval_token" not in tc["arguments"] for tc in containment_calls)

    holds_before, _ = await mcp_hub.call_tool("list_active_containment_holds", {})
    assert holds_before["hold_count"] == 0

    blocked, _ = await mcp_hub.call_tool(
        "execute_containment_workflow",
        {
            "asn_ids_csv": "ASN-7741,ASN-7748,ASN-7752",
            "lot_id": "LOT-2026-884",
            "substitute_lot_id": "LOT-2026-912",
            "reason": "unapproved direct confirm",
            "confirm": True,
        },
    )
    assert blocked["mode"] == "DRY_RUN_CONFIRMATION_REQUIRED"
    assert blocked["mutated_database"] is False
    assert blocked["error"] == "APPROVAL_TOKEN_REQUIRED"
    holds_blocked, _ = await mcp_hub.call_tool("list_active_containment_holds", {})
    assert holds_blocked["hold_count"] == 0

    commit = await agent.approve_pending_containment(ap_id)
    assert commit["ok"] is True
    assert commit["result"]["mode"] == "COMMITTED_CONTAINMENT_HOLD"

    holds_after, _ = await mcp_hub.call_tool("list_active_containment_holds", {})
    assert holds_after["hold_count"] == 1

    dup_res, _ = await mcp_hub.call_tool(
        "execute_containment_workflow",
        {
            "asn_ids_csv": "ASN-7741,ASN-7748,ASN-7752",
            "lot_id": "LOT-2026-884",
            "substitute_lot_id": "LOT-2026-912",
            "reason": "Cure oven #4 thermal excursion (+25.4C) linked to field DTC C0045-7A",
            "confirm": True,
        },
    )
    assert dup_res["mode"] == "IDEMPOTENT_DUPLICATE_BLOCKED"


@pytest.mark.asyncio
async def test_5_live_synapse_discover_and_immediate_agent_use(mcp_hub: MCPHub):
    await reset_demo_environment(mcp_hub)
    agent = AutoPulseAgent(hub=mcp_hub)

    gap_res = await agent.ask("Hot-swap LINE-HYD-02 onto clean lot right now.")
    assert "Capability Gap" in gap_res["answer_markdown"]

    disc = await run_live_discover(mcp_hub)
    assert disc["ok"] is True
    assert len(disc["before_tools"]) == 4
    assert len(disc["after_tools"]) == 5
    assert "hot_swap_line_lot" in disc["added_tools"]

    swap_res = await agent.ask("Hot-swap LINE-HYD-02 onto clean lot right now.")
    called_names = [tc["tool_name"] for tc in swap_res["tool_calls"]]
    assert "hot_swap_line_lot" in called_names
    assert "RUNNING_NOMINAL" in swap_res["answer_markdown"]

    await reset_demo_environment(mcp_hub)


@pytest.mark.asyncio
async def test_6_exportable_incident_audit_brief(mcp_hub: MCPHub):
    brief = await generate_incident_audit_brief(mcp_hub)
    assert brief["ok"] is True
    assert "NHTSA_Containment_Audit_Brief_LOT-2026-884_" in brief["filename"]
    assert brief["summary"]["exposed_units"] == 1540
    assert brief["summary"]["clean_units"] == 4250
    assert brief["summary"]["coverage_ratio"] == 2.76
    assert brief["summary"]["containment_reserve_usd"] == 336500.00
    assert brief["summary"]["prevented_8h_sla_usd"] == 840000.00
    assert brief["summary"]["net_savings_usd"] == 503500.00
    assert brief["summary"]["net_savings_usd"] == round(
        brief["summary"]["prevented_8h_sla_usd"] - brief["summary"]["containment_reserve_usd"],
        2,
    )
    assert f"${brief['summary']['containment_reserve_usd']:,.2f}" in brief["report_markdown"]

    md = brief["report_markdown"]
    assert "LOT-2026-884" in md
    assert "C0045-7A" in md
    assert "ASN-7741" in md
    assert "ASN-7748" in md
    assert "ASN-7752" in md
    assert "$336,500.00" in md
    assert "$840,000.00" in md
    assert "$503,500.00" in md
    assert "4,250 units" in md
    assert "LINE-HYD-02" in md

    # Verify FastAPI endpoint GET /api/incident-report via ASGI transport
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/incident-report")
        assert res.status_code == 200
        json_data = res.json()
        assert json_data["ok"] is True
        assert "$336,500.00" in json_data["report_markdown"]

        raw_res = await client.get("/api/incident-report?format=download")
        assert raw_res.status_code == 200
        assert "text/markdown" in raw_res.headers["content-type"]
        assert "attachment; filename=" in raw_res.headers.get("content-disposition", "")
        assert "$503,500.00" in raw_res.text

