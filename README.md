# AutoPulse — Cross-System Tier-1 Automotive Recall & Line-Stop Copilot

**Built on `@2ndbrainlabs-ai/synapse-cli` (v0.1.9) for the 2nd Brain Labs × Geek Room Vibe-a-thon — Track 3 (A copilot that works across two systems: Auto + Custom + Live `--discover`)**

> **One crisis, two isolated legacy systems, zero rewrites:** Synapse CLI turns a shop-floor **Plant MES API** (Hyderabad/Pune) and a corporate **OEM Warranty & QMS ERP** (Novi/Detroit) into runnable Model Context Protocol (MCP) servers in seconds — combining **Auto Mode**, **Custom Mode** (`confirm: bool` guarded workflow), **least-privilege endpoint curation**, and **live `synapse build --discover` hot-reloading**.

---

## High-DPI Visual Walkthrough

### 01 Console Overview & Step 1 Trace Lot Exposure
![AutoPulse Console Overview](docs/screenshots/01-console-overview.png)
*Progressive-disclosure stage card matching the exact concept design with warm architectural stone canvas (`#e8e5dd`), matte charcoal top bar (`#22201e`), 4-step connected stepper, thermal QA excursion alert banner, 3 KPI cards (1,540 exposed units, 4,250 clean stock, $840k SLA risk), and 3 OEM shipment cards.*

---

### 02 Step 2 Approve Containment & 8D SCAR Draft
![Cross-System Blast Radius Investigation](docs/screenshots/02-cross-system-blast-radius.png)
*Step 2 Approve Containment decision card: Draft 8D SCAR preview with 3 financial comparison tiles ($336,500 reserve, $840,000 prevented penalty, $503,500 net protected savings), clean replacement stock allocation, and single-click approval CTA.*

---

### 03 Step 3 Live Tool Discovery & Capability Gap
![Guarded Containment Confirmation Gate](docs/screenshots/03-confirmation-gate-and-hold.png)
*Step 3 Live Tool Discovery: Capability gap analysis identifying shop-floor risk on LINE-HYD-02, contrasting current 4-tool plant-mes MCP server against the new safe hot-swap route with embedded Synapse CLI terminal.*

---

### 04 Step 4 Line Hot-Swap & Slide-Over MCP Inspector
![Live Synapse Build Discover and Hot Swap](docs/screenshots/04-live-synapse-discover-hot-swap.png)
*Step 4 Line Hot-Swap & Remediation with slide-over MCP Inspector Drawer: Showing nominal shop-floor cell telemetry (0.4% scrap), IATF-16949 audit fingerprint, and live stdio JSON-RPC 2.0 wire stream.*

---

## For Judges — Track 3 Deliverables & Rubric Matrix

| Track 3 Requirement | How AutoPulse Delivers It | Implementation Reference |
| :--- | :--- | :--- |
| **Two separate codebases turned into two MCP servers with Synapse** | **System 1 (`systems/plant-mes`):** FastAPI + SQLite shop-floor MES -> `systems/plant-mes/synapse_auto_server.py`<br/>**System 2 (`systems/warranty-qms`):** FastAPI + SQLite OEM Warranty ERP -> `systems/warranty-qms/synapse_auto_server.py` + **Custom Mode** server `execute_containment_workflow_server.py` | `systems/plant-mes/synapse_auto_server.py`<br/>`systems/warranty-qms/synapse_auto_server.py`<br/>`systems/warranty-qms/execute_containment_workflow_server.py` |
| **Least-privilege endpoint curation** | **8 safe endpoints exposed out of 18 total legacy HTTP routes.** Dangerous PLC power-kill (`/internal/plc/emergency-halt`), audit-wiping (`DELETE /admin/lots/{id}/purge`), treasury wire (`/internal/credit-memo/wire`), and customer PII routes are strictly withheld. | `tests/test_autopulse_e2e.py::test_2_least_privilege_mcp_curation` |
| **At least two questions needing both systems** | **Q1 (Blast Radius & Telemetry Join):** Joins `LOT-2026-884` genealogy (`ASN-7741`, `ASN-7748`, `ASN-7752`, `LINE-HYD-02`) from MES with dealer `DTC C0045-7A` claims, NHTSA TREAD flags, and hourly SLA penalties from QMS.<br/>**Q2 (Urgency Ranking, Clean-Stock & Guarded Dry-Run):** Joins clean bin stock (`4,250 units`, 2.76x coverage) from MES with OEM SLA contracts and stages an 8D SCAR containment preview (`confirm=False`). | `tests/test_autopulse_e2e.py::test_3_cross_system_question_1_blast_radius`<br/>`tests/test_autopulse_e2e.py::test_4_cross_system_q2_confirmation_gate_and_idempotency` |
| **Confirmation step before mutating data + idempotency** | `execute_containment_workflow` enforces `confirm=False` dry-run first, commits `confirm=True` only via human sign-off, and blocks duplicate reserves via SHA-256 idempotency. | `copilot/agent.py`<br/>`tests/test_autopulse_e2e.py::test_4_cross_system_q2_confirmation_gate_and_idempotency` |
| **Live endpoint addition + `synapse build --discover` + immediate agent use** | Hot-swaps `POST /api/lines/{line_id}/hot-swap-lot/{substitute_lot_id}`, runs real `@2ndbrainlabs-ai/synapse-cli` `synapse build --discover` (`4 -> 5 tools` in <1s), hot-reloads MCP stdio, and immediately executes `hot_swap_line_lot` to restore nominal line health with zero downtime. | `copilot/discover_manager.py`<br/>`scripts/live_discover.sh`<br/>`tests/test_autopulse_e2e.py::test_5_live_synapse_discover_and_immediate_agent_use` |
| **NHTSA & Executive Containment Audit Brief (.md Export)** | Real-time IATF-16949 / NHTSA 49 CFR Part 573 compliance audit brief joining `LOT-2026-884` genealogy, DTC claims, active hold IDs, financial reserve math, and tool latencies. | `GET /api/incident-report`<br/>`tests/test_autopulse_e2e.py::test_6_exportable_incident_audit_brief` |

---

## Deterministic Verification & Financial Ledger

| Metric / Parameter | Value | System Source | Verification Check |
| :--- | :--- | :--- | :--- |
| **Defective Batch ID** | `LOT-2026-884` | Plant MES | Shore Hardness 82A, Cure Temp 195.4°C (+25.4°C excursion) |
| **Exposed Outbound Units** | `1,540` units | Plant MES | ASN-7741 (640u), ASN-7748 (520u), ASN-7752 (380u) |
| **Field Warranty Claims** | `14` claims ($42,800) | Warranty QMS | DTC C0045-7A hydraulic brake pressure loss |
| **NHTSA TREAD Safety Flags** | `2` safety flags | Warranty QMS | Critical hydraulic pressure loss reports |
| **Certified Clean Stock** | `4,250` units | Plant MES | LOT-2026-912 (1,850u), LOT-2026-915 (2,400u) — 2.76x coverage |
| **Containment Reserve** | `$336,500.00` | Warranty QMS | Ring-fenced warranty reserve across all 3 ASNs |
| **Prevented 8h SLA Penalty** | `$840,000.00` | Warranty QMS | Prevented OEM assembly line-down penalties |
| **Net Operational Savings** | **`$503,500.00`** | Cross-System | Net financial advantage achieved by rapid containment |
| **Idempotency Guarantee** | `ASN_ALREADY_CONTAINED` | Warranty QMS | SHA-256 fingerprint prevents duplicate financial reserves |

---

## Architecture & Strict Domain Isolation

```mermaid
flowchart TD
    subgraph S1["SYSTEM 1: Plant MES (Shop-Floor & Lot Traceability · Port 8201)"]
        MES_DB[("plant_mes.db (SQLite)")]
        MES_API["FastAPI Routes (9 total)"]
        MES_DB --- MES_API
        MES_SAFE["4 Curated Endpoints<br/>• trace_lot_genealogy<br/>• list_clean_substitute_lots<br/>• get_production_lines_status<br/>• get_shipment_manifest"]
        MES_DISC["+ 1 Live Discovered Endpoint<br/>• hot_swap_line_lot (via --discover)"]
        MES_WITHHELD["Deliberately Withheld Routes (Zero-Leakage):<br/>• POST /internal/plc/emergency-halt ($28k/hr line stop)<br/>• DELETE /admin/lots/purge (IATF audit wipe)<br/>• GET /internal/employees/badge-scans (biometric PII)"]
        MES_API --> MES_SAFE
        MES_API -.->|synapse build --discover| MES_DISC
    end

    subgraph S2["SYSTEM 2: Warranty & QMS ERP (OEM SLA & Recall Ledger · Port 8202)"]
        QMS_DB[("warranty_qms.db (SQLite)")]
        QMS_API["FastAPI Routes (9 total)"]
        QMS_OPS["Internal QMS SCAR Operations (Python)"]
        QMS_DB --- QMS_API
        QMS_DB --- QMS_OPS
        QMS_SAFE["4 Curated Read Endpoints (Auto Mode)<br/>• get_warranty_claims_by_shipment<br/>• get_oem_sla_contract<br/>• list_active_containment_holds<br/>• get_trending_dtc_faults"]
        QMS_CUSTOM["1 Composed Atomic Workflow (Custom Mode)<br/>• execute_containment_workflow (confirm: bool)"]
        QMS_WITHHELD["Deliberately Withheld Routes:<br/>• POST /internal/qms/quarantine-asn (unguarded)<br/>• POST /internal/credit-memo/wire (treasury risk)<br/>• GET /internal/vin-owners/pii (buyer PII)"]
        QMS_API --> QMS_SAFE
        QMS_OPS --> QMS_CUSTOM
    end

    subgraph SYNAPSE["2nd Brain Labs Synapse MCP Generation Layer"]
        MCP1["MCP Server 1: plant-mes (stdio)<br/>synapse_auto_server.py (4 -> 5 tools)"]
        MCP2["MCP Server 2: warranty-qms (stdio)<br/>synapse_auto_server.py (4 tools)"]
        MCP3["MCP Server 3: warranty-custom (stdio)<br/>execute_containment_workflow_server.py (1 guarded tool)"]
    end

    MES_SAFE -->|synapse build --auto| MCP1
    MES_DISC -->|synapse build --discover| MCP1
    QMS_SAFE -->|synapse build --auto| MCP2
    QMS_CUSTOM -->|synapse build --custom| MCP3

    subgraph HUB["Persistent stdio MCP Multi-Server Client Hub (copilot/mcp_hub.py)"]
        WIRE["Live JSON-RPC 2.0 Wire Inspector"]
        HOT["Dynamic MCP Client Hot-Reload (sub-second)"]
        GATE["Human Confirmation Gate (confirm=False -> confirm=True)"]
        REACT["Zero-Key Real MCP ReAct Engine / Multi-LLM Loop"]
    end

    MCP1 <-->|stdio JSON-RPC 2.0| HUB
    MCP2 <-->|stdio JSON-RPC 2.0| HUB
    MCP3 <-->|stdio JSON-RPC 2.0| HUB

    subgraph CONSUMERS["MCP Client Interfaces"]
        UI["AutoPulse War-Room Console (:8101)<br/>• Utilitarian Bento Layout<br/>• Live Discover Studio<br/>• NHTSA Audit Brief Export"]
        CLI["Terminal CLI (python -m copilot.cli demo)"]
        DESK["Claude Desktop / Cursor IDE (claude_desktop_and_cursor.json)"]
    end

    HUB --> UI
    HUB --> CLI
    HUB --> DESK
```

---

## Quickstart & Verification

### Prerequisites
- **Node.js 20+** and **Python 3.12+**
- Synapse CLI (`@2ndbrainlabs-ai/synapse-cli@0.1.9`)

```bash
# 1. Install Synapse CLI and Python dependencies
npm install -g @2ndbrainlabs-ai/synapse-cli @2ndbrainlabs-ai/synapse-mcp
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Launch Interactive War-Room Web Console
```bash
python scripts/start_all.py
```
Open **`http://localhost:8101`** — runs immediately with zero external API keys required (executes 100% real MCP stdio JSON-RPC 2.0 tool calls through Synapse's generated servers against both live SQLite FastAPI backends).

### Run Automated End-to-End Test Suite
```bash
pytest -v tests/test_autopulse_e2e.py
```
Spins up both isolated FastAPI backends, verifies domain schema isolation, checks least-privilege MCP curation, verifies Cross-System Q1 & Q2 + human confirmation gate + SHA-256 idempotency, executes live `@2ndbrainlabs-ai/synapse-cli` `synapse build --discover` (`4 -> 5 tools`), and validates immediate post-discovery line hot-swap.

---

## Least-Privilege Endpoint Selection Governance

| System | Exposed Tools (`Synapse MCP`) | Deliberately Withheld Routes | Governance Reason |
| :--- | :--- | :--- | :--- |
| **`plant-mes`** | `trace_lot_genealogy`<br/>`list_clean_substitute_lots`<br/>`get_production_lines_status`<br/>*(+ `hot_swap_line_lot` via `--discover`)* | `POST /internal/plc/emergency-halt`<br/>`DELETE /admin/lots/{lot_id}/purge`<br/>`GET /internal/employees/badge-scans`<br/>`GET /health` | Prevents hallucinated $28k–$42k/hr PLC line-stops, preserves IATF-16949 audit trails, and protects worker biometric PII. |
| **`warranty-qms`** | `get_warranty_claims_by_shipment`<br/>`get_oem_sla_contract`<br/>`list_active_containment_holds`<br/>`get_trending_dtc_faults`<br/>+ Custom: `execute_containment_workflow` | `POST /internal/qms/quarantine-asn`<br/>`POST /internal/credit-memo/wire`<br/>`GET /internal/vin-owners/pii`<br/>`GET /health` | Enforces all state mutations through the composed `confirm: bool` Custom workflow tool and isolates vehicle owner PII. |

---

## Using Generated Servers in Claude Desktop or Cursor

Copy `mcp-configs/claude_desktop_and_cursor.json` to your local Claude Desktop or Cursor configuration directory:

```json
{
  "mcpServers": {
    "plant-mes": {
      "command": "python",
      "args": ["-m", "mcp.server.fastmcp", "run", "systems/plant-mes/synapse_auto_server.py"]
    },
    "warranty-qms": {
      "command": "python",
      "args": ["-m", "mcp.server.fastmcp", "run", "systems/warranty-qms/synapse_auto_server.py"]
    },
    "warranty-custom": {
      "command": "python",
      "args": ["-m", "mcp.server.fastmcp", "run", "systems/warranty-qms/execute_containment_workflow_server.py"]
    }
  }
}
```

To regenerate MCP servers from scratch with Synapse CLI:
```bash
./scripts/build_mcp_servers.sh
```
