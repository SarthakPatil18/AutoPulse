# Demo Video Script — AutoPulse (Track 3)

Target Length: 1 min 55 sec - 2 min 15 sec (concise, high-signal, covers all judging criteria).

---

### 0:00 - 0:20 | The Real-World Automotive Supplier Crisis
- **Screen:** AutoPulse War-Room UI (Utilitarian Bento Strip, 2 Registered Silos: Plant MES :8201 and Warranty QMS :8202).
- **Voiceover:**
  > "When a Tier-1 automotive supplier discovers a defective elastomer cure batch in Hyderabad, the answer never lives in one database. Shop-floor MES knows lot genealogy, active CNC lines, and outbound ASN manifests — zero warranty or SLA contracts. Corporate QMS in Novi knows dealer DTC claims, NHTSA TREAD flags, and $42,000/hour OEM line-stop penalties — zero lot numbers. Instead of a 6-month ERP rewrite, we used 2nd Brain Labs' Synapse CLI to make both legacy systems agent-ready in under 60 seconds."

---

### 0:20 - 0:50 | Cross-System Question 1 & Least-Privilege Governance
- **Action:** Click preset **01 Cross-System Trace**, observe the live MCP wire log on the right.
- **Voiceover:**
  > "Question one: Viton seal lot `LOT-2026-884` failed thermal QA — who is exposed? Watch the live JSON-RPC wire stream: AutoPulse calls Synapse's `plant-mes` MCP server to trace `LOT-2026-884` to three shipments (`ASN-7741`, `ASN-7748`, `ASN-7752` — 1,540 units total) and detects that `LINE-HYD-02` is actively running the bad lot. It joins `warranty-qms` by `asn_id`, revealing 6 active `DTC C0045-7A` brake-pressure claims and 2 NHTSA TREAD flags in Detroit, while `ASN-7748` sits unopened on the Chakan dock just 4.5 hours from chassis marriage."

---

### 0:50 - 1:25 | Cross-System Question 2 + Synapse Custom Mode Confirmation Gate
- **Action:** Click preset **02 Containment Gate**, review the inverted `#26251e` confirmation card, then click **Approve & Execute Hold**.
- **Voiceover:**
  > "Question two: prioritize containment and verify clean stock. AutoPulse confirms 4,250 QA-certified clean units across Hyderabad and Pune — 2.76x coverage — and calls our Synapse Custom Mode composed workflow tool `execute_containment_workflow` with `confirm=False`. Zero rows mutate until the operator reviews the $336,500 reserve versus $840,000 in prevented SLA penalties and clicks Approve — committing an immutable 8D SCAR with SHA-256 idempotency."

---

### 1:25 - 2:05 | Live Endpoint Addition + Synapse `build --discover` + Hot-Swap Execution
- **Action:** Click preset **03 Live Discovery** (watch Synapse CLI terminal detect route and generate `synapse_auto_server_2.py`), then click preset **04 Hot-Swap Execution**.
- **Voiceover:**
  > "Finally, `LINE-HYD-02` is still stamping the bad lot. We deliberately withheld the legacy `/internal/plc/emergency-halt` route during Synapse curation because hard-killing PLC power costs $28k/hr in JIT penalties. Watch what happens when Plant Engineering ships `POST /api/lines/{line_id}/hot-swap-lot/{substitute_lot_id}`: the real Synapse CLI rescans `plant-mes` in under a second via `--discover`, expands our MCP server from 4 to 5 tools, hot-reloads MCP stdio, and AutoPulse immediately calls `hot_swap_line_lot` — flipping `LINE-HYD-02` to `RUNNING_NOMINAL` on clean batch `LOT-2026-915` with zero line-stop."
