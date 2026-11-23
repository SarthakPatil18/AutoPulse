# ⚡ AutoPulse — Cross-System Tier-1 Automotive Recall & Line-Stop Copilot

**Built on `@2ndbrainlabs-ai/synapse-cli` (v0.1.9) for the 2nd Brain Labs × Geek Room Vibe-a-thon — Track 3 (`A copilot that works across two systems`)**

> **One crisis, two isolated legacy systems, zero rewrites:** Synapse CLI turns a shop-floor **Plant MES API** (Hyderabad/Pune) and a corporate **OEM Warranty & QMS ERP** (Novi/Detroit) into runnable Model Context Protocol (MCP) servers in seconds — combining **Auto Mode**, **Custom Mode** (`confirm: bool` guarded workflow), **least-privilege endpoint curation**, and **live `synapse build --discover` hot-reloading**.

---

## 🏆 For Judges — Official Track 3 Deliverables & Rubric Matrix

| Official Track 3 Requirement | How AutoPulse Delivers It | Where to Verify |
| :--- | :--- | :--- |
| **Two separate codebases turned into two MCP servers with Synapse** | **System 1 (`systems/plant-mes`):** Unmodified FastAPI + SQLite shop-floor MES → `systems/plant-mes/synapse_auto_server.py` (`sess_423a20d8…`)<br/>**System 2 (`systems/warranty-qms`):** Unmodified FastAPI + SQLite OEM Warranty ERP → `systems/warranty-qms/synapse_auto_server.py` (`sess_66e46843…`) + Optional **Custom Mode** server `execute_containment_workflow_server.py` | `systems/plant-mes/synapse_auto_server.py`<br/>`systems/warranty-qms/synapse_auto_server.py`<br/>`systems/warranty-qms/execute_containment_workflow_server.py` |
| **Least-privilege endpoint curation** *(Page 7: "Expose only what the agent needs… counts in judging")* | **8 safe endpoints exposed out of 18 total legacy HTTP routes.** Dangerous PLC power-kill (`/internal/plc/emergency-halt`), audit-wiping (`DELETE /admin/lots/{id}/purge`), treasury wire (`/internal/credit-memo/wire`), and employee/VIN owner PII routes are strictly withheld. | UI Tab `🛡️ Least-Privilege & MCP Configs` & `test_2_least_privilege_mcp_curation` |
| **At least two questions needing both systems** | **Q1 (Blast Radius & Telemetry Join):** Joins `LOT-2026-884` genealogy (`ASN-7741`, `ASN-7748`, `ASN-7752`, `LINE-HYD-02`) from MES with Novi dealer `DTC C0045-7A` claims, NHTSA TREAD flags, and $/hr SLA penalties from QMS.<br/>**Q2 (Urgency Ranking, Clean-Stock & Guarded Dry-Run):** Joins Chakan `4.5h` dock cutover & clean bin stock (`4,250 units`) from MES with OEM SLA contracts & stages an 8D SCAR containment preview (`confirm=False`). | UI `Step 01` & `Step 02` · `python -m copilot.cli demo` · `test_3` & `test_4` |
| **Confirmation step before mutating data + idempotency** | `execute_containment_workflow` enforces `confirm=False` dry-run first, unlocks `confirm=True` only via human sign-off, and blocks duplicate reserves via ASN + SHA-256 idempotency. | `copilot/agent.py` · `test_4_cross_system_q2_confirmation_gate_and_idempotency` |
| **Live endpoint addition + `synapse build --discover` + immediate agent use** | Ships `POST /api/lines/{line_id}/hot-swap-lot/{substitute_lot_id}` (`hot_swap_routes.py`), runs the **real `@2ndbrainlabs-ai/synapse-cli` `synapse build --discover`** (`4 → 5 tools` in <1s), hot-reloads MCP `stdio`, and immediately swaps `LINE-HYD-02` onto clean stock with zero line-stop! | UI Tab `🔬 Live synapse build --discover` · `./scripts/live_discover.sh` · `test_5` |
| **NHTSA & Executive Containment Audit Brief (.md Export)** | Real-time IATF-16949 / NHTSA 49 CFR Part 573 audit brief joining `LOT-2026-884` genealogy, DTC `C0045-7A` claims, active `HOLD-*` quarantine IDs, $336.5k reserve vs $840k SLA savings math, and live MCP tool call latencies. | UI Topbar Button, `GET /api/incident-report` & `test_6` |

---

## 🏗️ Architecture & Strict Domain Isolation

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
        UI["AutoPulse War-Room Console (:8101)<br/>• Live Twin Telemetry<br/>• Live Discover Studio<br/>• NHTSA Audit Brief Export"]
        CLI["Terminal CLI (python -m copilot.cli demo)"]
        DESK["Claude Desktop / Cursor IDE (claude_desktop_and_cursor.json)"]
    end

    HUB --> UI
    HUB --> CLI
    HUB --> DESK
```

```text
 ┌────────────────────────────────────────────────────────────────────────────┐
 │ SYSTEM 1: systems/plant-mes (FastAPI · :8201 · plant_mes.db)               │
 │  • Supplier elastomer/metal batch lots (LOT-2026-884, LOT-2026-912, -915)  │
 │  • Hyderabad & Pune CNC cells (LINE-HYD-02) + outbound ASN manifests       │
 │  • ZERO warranty claims, ZERO DTC codes, ZERO OEM SLA penalty rates        │
 └───────────────────────┬────────────────────────────────────────────────────┘
                         │  synapse build --auto (+ live --discover: 4 -> 5 tools)
                         ▼
         [ MCP Server #1: systems/plant-mes/synapse_auto_server.py ]
                         │
                         │  Official Python MCP SDK (stdio JSON-RPC 2.0)
                         ▼
 ┌────────────────────────────────────────────────────────────────────────────┐
 │ AUTOPULSE CROSS-SYSTEM COPILOT & WAR-ROOM CONSOLE (:8101)                  │
 │  • Joins MES × QMS by `asn_id` & `oem_code`                                │
 │  • Live JSON-RPC 2.0 MCP Wire Inspector + Human Confirmation Gate          │
 │  • Works with Groq / Gemini / OpenAI / Anthropic OR Zero-Key Real MCP Mode │
 └───────────────────────▲────────────────────────────────────────────────────┘
                         │  Official Python MCP SDK (stdio JSON-RPC 2.0)
                         │
         [ MCP Server #2: systems/warranty-qms/synapse_auto_server.py ]
         [ MCP Server #3: execute_containment_workflow_server.py (Custom) ]
                         ▲
                         │  synapse build --auto + synapse build --custom
 ┌───────────────────────┴────────────────────────────────────────────────────┐
 │ SYSTEM 2: systems/warranty-qms (FastAPI · :8202 · warranty_qms.db)         │
 │  • Dealer warranty claims (DTC C0045-7A) & NHTSA TREAD safety flags        │
 │  • OEM SLA contracts ($28k–$42k/hr line-stop penalties) & 8D SCAR holds    │
 │  • ZERO raw lot numbers, ZERO shop-floor line IDs, ZERO bin stock          │
 └────────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 60-Second Quickstart

### Prerequisites
- **Node.js 20+** and **Python 3.12+**
- Install Synapse CLI:
  ```bash
  npm install -g @2ndbrainlabs-ai/synapse-cli @2ndbrainlabs-ai/synapse-mcp
  pip install -r requirements.txt
  ```

### Option A — Launch the Interactive War-Room Web Console (Recommended!)
```bash
python scripts/start_all.py
```
Open **`http://localhost:8101`** — works **immediately with zero API keys required** (executes 100% real MCP `stdio` JSON-RPC 2.0 tool calls through Synapse's generated servers against both live SQLite FastAPI apps!).
- Want live cloud LLM tool-calling? Click **`⚙ Engine`** in the top bar (or set `GROQ_API_KEY` / `GEMINI_API_KEY` / `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` in `.env`).

### Option B — Run the Complete 4-Step Walkthrough in Terminal CLI
```bash
# With systems running (or let pytest launch them automatically below):
python -m copilot.cli demo
```

### Option C — Run the Automated End-to-End Verification Suite
```bash
pytest -v tests/test_autopulse_e2e.py
```
Spins up both isolated FastAPI backends, verifies schema isolation, checks least-privilege MCP curation, verifies Cross-System Q1 & Q2 + human confirmation gate + SHA-256 idempotency, runs the **real `@2ndbrainlabs-ai/synapse-cli` `synapse build --discover`** (`4 → 5 tools`), and verifies immediate post-discovery line hot-swap!

---

## 🛡️ Why Least-Privilege Endpoint Selection Matters Here

| System | Exposed Tools (`Synapse MCP`) | Deliberately Withheld Routes | Why Withheld |
| :--- | :--- | :--- | :--- |
| **`plant-mes`** | `trace_lot_genealogy`<br/>`list_clean_substitute_lots`<br/>`get_production_lines_status`<br/>`get_shipment_manifest`<br/>*(+ `hot_swap_line_lot` via `--discover`)* | `POST /internal/plc/emergency-halt`<br/>`DELETE /admin/lots/{lot_id}/purge`<br/>`GET /internal/employees/badge-scans`<br/>`GET /health` | Prevents hallucinated $28k–$42k/hr PLC line-stops, preserves IATF-16949 audit trails, and protects shop-floor worker biometric PII. |
| **`warranty-qms`** | `get_warranty_claims_by_shipment`<br/>`get_oem_sla_contract`<br/>`list_active_containment_holds`<br/>`get_trending_dtc_faults`<br/>+ Custom: `execute_containment_workflow` | `POST /internal/qms/quarantine-asn`<br/>`POST /internal/credit-memo/wire`<br/>`GET /internal/vin-owners/pii`<br/>`GET /health` | Forces all state changes through the composed `confirm: bool` Custom workflow tool and keeps retail vehicle owner PII out of LLM context. |

---

## 🔌 Using the Generated Servers in Claude Desktop or Cursor

Copy `mcp-configs/claude_desktop_and_cursor.json` (or grab the live Local / Hosted `@2ndbrainlabs-ai/synapse-mcp` snippet directly from the **🛡️ Least-Privilege & MCP Configs** tab in the UI).

To rebuild both MCP servers from scratch with Synapse CLI at any time:
```bash
./scripts/build_mcp_servers.sh
```
