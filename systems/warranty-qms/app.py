"""
Apex Drivetrain — Legacy OEM Warranty, Field Telemetry & QMS ERP API (System 2).

Domain Scope:
- Dealer warranty claims & vehicle DTC diagnostic telemetry (indexed by ASN shipment ID)
- NHTSA Early-Warning TREAD safety flags
- OEM Customer SLA contracts & hourly line-stop penalty schedules
- Quality Management System (QMS) containment holds & 8D SCAR ledger

Strict Domain Isolation:
- Contains ZERO raw elastomer lot numbers, plant CNC line IDs, cure-oven temperatures,
  or Pune/Hyderabad warehouse bin inventory (those live exclusively in System 1: plant-mes).
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("WARRANTY_QMS_DB", str(BASE_DIR / "warranty_qms.db")))

app = FastAPI(
    title="Apex Drivetrain OEM Warranty & QMS ERP (Legacy v3.1)",
    description="Corporate quality ERP for dealer warranty claims, NHTSA TREAD telemetry, and OEM SLA contracts.",
    version="3.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RawQuarantinePayload(BaseModel):
    asn_id: str
    reason: str


class RawCreditMemoPayload(BaseModel):
    oem_code: str
    wire_amount_usd: float


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def seed_qms_db(force_reset: bool = False) -> None:
    conn = get_conn()
    cur = conn.cursor()
    if force_reset:
        cur.executescript(
            """
            DROP TABLE IF EXISTS oem_sla_contracts;
            DROP TABLE IF EXISTS asn_oem_registry;
            DROP TABLE IF EXISTS warranty_claims;
            DROP TABLE IF EXISTS containment_holds;
            DROP TABLE IF EXISTS containment_approval_tokens;
            """
        )

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS oem_sla_contracts (
            oem_code TEXT PRIMARY KEY,
            oem_name TEXT NOT NULL,
            hq_region TEXT NOT NULL,
            program_name TEXT NOT NULL,
            tier_priority TEXT NOT NULL,
            line_stop_penalty_per_hr_usd REAL NOT NULL,
            containment_unit_reserve_usd REAL NOT NULL,
            nhtsa_reporting_window_hrs INTEGER NOT NULL,
            quality_contact_role TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS asn_oem_registry (
            asn_id TEXT PRIMARY KEY,
            oem_code TEXT NOT NULL,
            invoice_id TEXT NOT NULL,
            billed_units INTEGER NOT NULL,
            delivery_milestone TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS warranty_claims (
            claim_id TEXT PRIMARY KEY,
            asn_id TEXT NOT NULL,
            oem_code TEXT NOT NULL,
            dtc_code TEXT NOT NULL,
            symptom TEXT NOT NULL,
            dealer_city TEXT NOT NULL,
            odometer_km INTEGER NOT NULL,
            nhtsa_tread_flag INTEGER NOT NULL,
            dealer_repair_usd REAL NOT NULL,
            filed_utc TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS containment_holds (
            hold_id TEXT PRIMARY KEY,
            scar_id TEXT NOT NULL,
            lot_id TEXT NOT NULL,
            substitute_lot_id TEXT NOT NULL,
            asn_ids_json TEXT NOT NULL,
            reason TEXT NOT NULL,
            reserve_usd REAL NOT NULL,
            status TEXT NOT NULL,
            audit_sha256 TEXT NOT NULL,
            created_utc TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS containment_approval_tokens (
            token TEXT PRIMARY KEY,
            fingerprint TEXT NOT NULL,
            expires_at REAL NOT NULL,
            consumed INTEGER NOT NULL DEFAULT 0
        );
        """
    )

    existing = cur.execute("SELECT COUNT(*) AS cnt FROM oem_sla_contracts").fetchone()["cnt"]
    if existing == 0:
        cur.executemany(
            """
            INSERT INTO oem_sla_contracts (
                oem_code, oem_name, hq_region, program_name, tier_priority,
                line_stop_penalty_per_hr_usd, containment_unit_reserve_usd,
                nhtsa_reporting_window_hrs, quality_contact_role
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "OEM-DETROIT-EV",
                    "Great Lakes EV Motors",
                    "Novi / Detroit, MI (USA)",
                    "E-Pickup Regen Brake Platform MY27",
                    "TIER1_SAFETY_CRITICAL",
                    42000.0,
                    310.0,
                    24,
                    "VP Global Supplier Quality — North America",
                ),
                (
                    "OEM-CHAKAN-SUV",
                    "Deccan Mobility Ltd.",
                    "Chakan, Pune (India)",
                    "Flagship Electric SUV Trim B",
                    "TIER1_JIT_SEQUENCED",
                    28000.0,
                    145.0,
                    48,
                    "Head of Plant Inbound Quality — Chakan",
                ),
                (
                    "OEM-STUTTGART-GT",
                    "Bavaria Performance AG",
                    "Stuttgart (Germany)",
                    "GT Sport Brake Axle Module",
                    "TIER1_EXPORT_AIR",
                    35000.0,
                    165.0,
                    36,
                    "Director Supplier Containment — EU",
                ),
            ],
        )

        cur.executemany(
            """
            INSERT INTO asn_oem_registry (
                asn_id, oem_code, invoice_id, billed_units, delivery_milestone
            ) VALUES (?, ?, ?, ?, ?)
            """,
            [
                ("ASN-7741", "OEM-DETROIT-EV", "INV-2026-9910", 640, "INSTALLED_IN_CUSTOMER_FLEET"),
                ("ASN-7748", "OEM-CHAKAN-SUV", "INV-2026-9942", 520, "DOCK_STAGED_PRE_MARRIAGE"),
                ("ASN-7752", "OEM-STUTTGART-GT", "INV-2026-9965", 380, "CUSTOMS_AIR_TRANSIT"),
                ("ASN-7760", "OEM-DETROIT-EV", "INV-2026-9820", 700, "INSTALLED_IN_CUSTOMER_FLEET"),
            ],
        )

        cur.executemany(
            """
            INSERT INTO warranty_claims (
                claim_id, asn_id, oem_code, dtc_code, symptom, dealer_city,
                odometer_km, nhtsa_tread_flag, dealer_repair_usd, filed_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "CLM-9041",
                    "ASN-7741",
                    "OEM-DETROIT-EV",
                    "C0045-7A",
                    "Rear caliper primary Viton seal thermal weep under regen-blended braking",
                    "Novi, MI",
                    612,
                    1,
                    3450.0,
                    "2026-11-20T15:10:00Z",
                ),
                (
                    "CLM-9042",
                    "ASN-7741",
                    "OEM-DETROIT-EV",
                    "C0045-7A",
                    "Brake fluid pressure drop warning + soft pedal after highway descent",
                    "Ann Arbor, MI",
                    845,
                    1,
                    3620.0,
                    "2026-11-21T09:40:00Z",
                ),
                (
                    "CLM-9043",
                    "ASN-7741",
                    "OEM-DETROIT-EV",
                    "C0045-7A",
                    "Caliper piston seal micro-extrusion verified on dealer teardown",
                    "Dearborn, MI",
                    490,
                    0,
                    2890.0,
                    "2026-11-21T18:22:00Z",
                ),
                (
                    "CLM-9044",
                    "ASN-7741",
                    "OEM-DETROIT-EV",
                    "C0045-7A",
                    "Rear right caliper fluid seepage detected during pre-delivery inspection",
                    "Troy, MI",
                    118,
                    0,
                    2680.0,
                    "2026-11-22T11:05:00Z",
                ),
                (
                    "CLM-9045",
                    "ASN-7741",
                    "OEM-DETROIT-EV",
                    "C0045-7A",
                    "Low brake circuit pressure DTC C0045-7A logged in telematics gateway",
                    "Columbus, OH",
                    730,
                    0,
                    2910.0,
                    "2026-11-22T16:50:00Z",
                ),
                (
                    "CLM-9046",
                    "ASN-7741",
                    "OEM-DETROIT-EV",
                    "C0045-7A",
                    "Secondary seal swell confirmed at service bay bench pressure test",
                    "Chicago, IL",
                    540,
                    0,
                    2850.0,
                    "2026-11-23T01:30:00Z",
                ),
            ],
        )

    conn.commit()
    conn.close()


seed_qms_db(force_reset=False)


# ============================================================================
# CURATED AGENT-SAFE READ ENDPOINTS (Exposed via Synapse Auto Mode)
# ============================================================================


@app.get("/api/warranty/by-shipment/{asn_id}")
def get_warranty_claims_by_shipment(asn_id: str) -> dict[str, Any]:
    """Retrieve dealer warranty claims, DTC fault codes, NHTSA TREAD safety flags, and repair cost for an ASN shipment."""
    conn = get_conn()
    reg = conn.execute("SELECT * FROM asn_oem_registry WHERE asn_id = ?", (asn_id,)).fetchone()
    if not reg:
        conn.close()
        raise HTTPException(status_code=404, detail=f"ASN {asn_id} not registered in Warranty QMS")

    claims = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM warranty_claims WHERE asn_id = ? ORDER BY filed_utc DESC",
            (asn_id,),
        ).fetchall()
    ]
    holds = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM containment_holds WHERE asn_ids_json LIKE ?",
            (f'%"{asn_id}"%',),
        ).fetchall()
    ]
    conn.close()

    tread_flags = sum(1 for c in claims if c["nhtsa_tread_flag"] == 1)
    total_repair_usd = round(sum(c["dealer_repair_usd"] for c in claims), 2)
    return {
        "system": "warranty-qms",
        "asn_id": asn_id,
        "oem_code": reg["oem_code"],
        "invoice_id": reg["invoice_id"],
        "billed_units": reg["billed_units"],
        "delivery_milestone": reg["delivery_milestone"],
        "claim_count": len(claims),
        "nhtsa_tread_flag_count": tread_flags,
        "total_claimed_repair_usd": total_repair_usd,
        "claims": claims,
        "containment_status": "CONTAINED" if holds else "UNCONTAINED",
        "active_holds": holds,
    }


@app.get("/api/contracts/oem/{oem_code}/sla")
def get_oem_sla_contract(oem_code: str) -> dict[str, Any]:
    """Fetch contractual OEM line-stop penalty rate per hour, unit containment reserve, and NHTSA reporting SLA."""
    conn = get_conn()
    row = conn.execute("SELECT * FROM oem_sla_contracts WHERE oem_code = ?", (oem_code,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail=f"OEM contract {oem_code} not found")
    return {"system": "warranty-qms", "contract": dict(row)}


@app.get("/api/qms/holds")
def list_active_containment_holds() -> dict[str, Any]:
    """List all active QMS containment holds, 8D SCAR IDs, financial reserves, and SHA-256 audit hashes."""
    conn = get_conn()
    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM containment_holds ORDER BY created_utc DESC"
        ).fetchall()
    ]
    for r in rows:
        r["asn_ids"] = json.loads(r["asn_ids_json"])
    conn.close()
    return {
        "system": "warranty-qms",
        "hold_count": len(rows),
        "holds": rows,
    }


@app.get("/api/warranty/summary/trending-dtcs")
def get_trending_dtc_faults() -> dict[str, Any]:
    """Summarize spiking diagnostic trouble codes (DTCs), affected ASN shipments, and NHTSA TREAD counts across OEM fleets."""
    conn = get_conn()
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT dtc_code, oem_code, asn_id, COUNT(*) AS claim_count,
                   SUM(nhtsa_tread_flag) AS tread_flags,
                   ROUND(SUM(dealer_repair_usd), 2) AS total_repair_usd
            FROM warranty_claims
            GROUP BY dtc_code, oem_code, asn_id
            ORDER BY claim_count DESC
            """
        ).fetchall()
    ]
    conn.close()
    return {"system": "warranty-qms", "trending_dtcs": rows}


# ============================================================================
# DELIBERATELY WITHHELD LEGACY ENDPOINTS (Guarded or Restricted from Auto MCP)
# ============================================================================


@app.post("/internal/qms/quarantine-asn")
def raw_unguarded_quarantine(payload: RawQuarantinePayload) -> dict[str, Any]:
    """WITHHELD MUTATION: Bypasses 8D SCAR validation, reserve calculation, and human confirmation."""
    return {"quarantined": payload.asn_id}


@app.post("/internal/credit-memo/wire")
def raw_erp_wire_credit(payload: RawCreditMemoPayload) -> dict[str, Any]:
    """WITHHELD FINANCIAL MUTATION: Triggers irreversible treasury wire credit to OEM."""
    return {"wired_usd": payload.wire_amount_usd}


@app.get("/internal/vin-owners/pii")
def raw_vin_owner_pii() -> dict[str, Any]:
    """WITHHELD PRIVACY ROUTE: Retail vehicle buyer names, home addresses, and phone numbers."""
    return {"pii_restricted": True}


@app.get("/health")
def health_check() -> dict[str, Any]:
    """Infrastructure readiness probe."""
    return {"ok": True, "service": "warranty-qms"}


@app.post("/internal/demo/reset")
def demo_reset_qms() -> dict[str, Any]:
    """Internal test/demo fixture reset (withheld from MCP tools)."""
    seed_qms_db(force_reset=True)
    return {"ok": True, "reset": "warranty-qms"}
