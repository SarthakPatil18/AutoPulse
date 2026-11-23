# 🎬 2-Minute Winning Demo Video Script — AutoPulse (Track 3)

> **Target Length:** 1 min 55 sec – 2 min 15 sec (punchy, zero dead air, every judge checkbox shown live)

---

### 0:00 – 0:20 · The Real-World Automotive Supplier Crisis
- **Screen:** AutoPulse War-Room UI (`⚡ Cross-System Copilot` + `🏭 Shop-Floor & QMS Twin`).
- **Say:**
  > *"When a Tier-1 automotive supplier discovers a bad elastomer cure batch in Hyderabad, the answer never lives in one database. Shop-floor MES knows lot genealogy, active CNC lines, and outbound ASN manifests — zero warranty or SLA contracts. Corporate QMS in Novi knows dealer DTC claims, NHTSA TREAD flags, and $42,000/hour OEM line-stop penalties — zero lot numbers. Instead of a 6-month ERP rewrite, we used 2nd Brain Labs' Synapse CLI to make both legacy systems agent-ready in under 60 seconds."*

### 0:20 – 0:50 · Cross-System Question #1 & Least-Privilege Governance
- **Click:** **Step 01 (`Trace Blast Radius & Claims`)**, then expand a frame in the right-hand **Live MCP JSON-RPC 2.0 Wire Inspector**.
- **Say:**
  > *"First question: Viton seal lot `LOT-2026-884` failed thermal QA — who is exposed? Watch the live JSON-RPC wire rail: AutoPulse calls Synapse's `plant-mes` MCP server to trace `LOT-2026-884` to three shipments (`ASN-7741`, `ASN-7748`, `ASN-7752` — 1,540 units) and catches that `LINE-HYD-02` is still running it right now! It then joins `warranty-qms` by `asn_id`, revealing 6 active `DTC C0045-7A` brake-pressure claims and 2 NHTSA TREAD flags in Detroit, while `ASN-7748` is sitting unopened on the Chakan dock just 4.5 hours from chassis marriage."*

### 0:50 – 1:25 · Cross-System Question #2 + Synapse Custom Mode Confirmation Gate
- **Click:** **Step 02 (`Rank Urgency & Dry-Run Hold`)**, point at the **Human Confirmation Gate Card**, then click **`✓ Approve & Execute via MCP (confirm=True)`**.
- **Say:**
  > *"Second question: prioritize containment and verify clean stock. AutoPulse confirms 4,250 QA-certified clean units across Hyderabad and Pune — 2.76× coverage — and calls our Synapse Custom Mode composed workflow tool `execute_containment_workflow` with `confirm=False`. Zero rows change until the operator reviews the $336k reserve versus $840k in prevented SLA penalties and clicks Approve — committing an immutable 8D SCAR with SHA-256 idempotency."*

### 1:25 – 2:00 · Live Endpoint Addition + `synapse build --discover` + Immediate Use
- **Click:** Tab **`🔬 Live synapse build --discover`** -> click **`1. Test Pre-Update Capability Gap`** -> then click **`▶ 2. Ship Endpoint & Run synapse build --discover`** -> click **`⚡ Now Run Step 04`**.
- **Say:**
  > *"Finally, `LINE-HYD-02` is still stamping the bad lot. We deliberately withheld the legacy `/internal/plc/emergency-halt` route during Synapse curation because hard-killing PLC power costs $28k/hr in JIT penalties. Watch what happens when Plant Engineering ships `POST /api/lines/{line_id}/hot-swap-lot/{substitute_lot_id}` and we click `synapse build --discover`: the real Synapse CLI rescans `plant-mes` in under a second, expands our MCP server from 4 to 5 tools, hot-reloads MCP stdio, and AutoPulse immediately calls `hot_swap_line_lot` — flipping `LINE-HYD-02` to `RUNNING_NOMINAL` on clean batch `LOT-2026-915` with zero line-stop."*
