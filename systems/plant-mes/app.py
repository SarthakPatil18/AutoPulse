"""
Apex Drivetrain — Legacy Shop-Floor MES & Lot Traceability API (System 1).

Domain Scope:
- Raw material elastomer/metal batch lots & lab QA metrics
- Hyderabad & Pune CNC/stamping production lines
- Warehouse clean-stock staging bins
- Outbound OEM Advance Shipping Notice (ASN) pallet manifests

Strict Domain Isolation:
- Contains ZERO customer warranty claims, dealer DTC faults, OEM SLA penalty rates,
  or financial reserve records (those live exclusively in System 2: warranty-qms).
"""
from __future__ import annotations

import importlib.util
import os
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("PLANT_MES_DB", str(BASE_DIR / "plant_mes.db")))
HOT_SWAP_MODULE_PATH = BASE_DIR / "hot_swap_routes.py"

app = FastAPI(
    title="Apex Drivetrain Plant MES (Legacy v2.4)",
    description="Shop-floor lot genealogy, stamping line status, warehouse bin stock, and ASN manifests.",
    version="2.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class PlcEmergencyHaltPayload(BaseModel):
    line_id: str
    operator_pin: str


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def seed_mes_db(force_reset: bool = False) -> None:
    conn = get_conn()
    cur = conn.cursor()
    if force_reset:
        cur.executescript(
            """
            DROP TABLE IF EXISTS lots;
            DROP TABLE IF EXISTS production_lines;
            DROP TABLE IF EXISTS asn_shipments;
            DROP TABLE IF EXISTS line_swap_audit;
            """
        )

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS lots (
            lot_id TEXT PRIMARY KEY,
            part_number TEXT NOT NULL,
            part_name TEXT NOT NULL,
            supplier_name TEXT NOT NULL,
            plant_bin TEXT NOT NULL,
            qa_status TEXT NOT NULL,
            cure_temp_c REAL NOT NULL,
            shore_hardness REAL NOT NULL,
            available_units INTEGER NOT NULL,
            qa_notes TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS production_lines (
            line_id TEXT PRIMARY KEY,
            plant_site TEXT NOT NULL,
            line_name TEXT NOT NULL,
            part_number TEXT NOT NULL,
            active_lot_id TEXT NOT NULL,
            status TEXT NOT NULL,
            cadence_units_per_hr INTEGER NOT NULL,
            scrap_rate_pct REAL NOT NULL,
            last_changeover_utc TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS asn_shipments (
            asn_id TEXT PRIMARY KEY,
            lot_id TEXT NOT NULL,
            part_number TEXT NOT NULL,
            oem_code TEXT NOT NULL,
            destination_plant TEXT NOT NULL,
            quantity_units INTEGER NOT NULL,
            transit_status TEXT NOT NULL,
            carrier_awb TEXT NOT NULL,
            vin_batch_range TEXT NOT NULL,
            dock_cutover_hours REAL NOT NULL,
            shipped_utc TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS line_swap_audit (
            swap_id INTEGER PRIMARY KEY AUTOINCREMENT,
            line_id TEXT NOT NULL,
            previous_lot_id TEXT NOT NULL,
            new_lot_id TEXT NOT NULL,
            units_reserved INTEGER NOT NULL,
            swapped_utc TEXT NOT NULL
        );
        """
    )

    existing = cur.execute("SELECT COUNT(*) AS cnt FROM lots").fetchone()["cnt"]
    if existing == 0:
        cur.executemany(
            """
            INSERT INTO lots (
                lot_id, part_number, part_name, supplier_name, plant_bin,
                qa_status, cure_temp_c, shore_hardness, available_units, qa_notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "LOT-2026-884",
                    "BRK-SEAL-440V",
                    "Dual-Piston Regen Brake Caliper Viton Seal",
                    "Kaveri Elastomers Tier-2",
                    "HYDERABAD-QUAR-Q1",
                    "QA_THERMAL_FAIL",
                    215.4,
                    61.2,
                    310,
                    "Cure oven #4 thermal excursion (+25.4C over spec); post-aging tensile retention failed IATF-16949 bench test.",
                ),
                (
                    "LOT-2026-912",
                    "BRK-SEAL-440V",
                    "Dual-Piston Regen Brake Caliper Viton Seal",
                    "Kaveri Elastomers Tier-2",
                    "HYDERABAD-BIN-A4",
                    "QA_CERTIFIED_CLEAN",
                    189.8,
                    75.1,
                    1850,
                    "100% laser-durometer + 72h 200C thermal soak certified clean.",
                ),
                (
                    "LOT-2026-915",
                    "BRK-SEAL-440V",
                    "Dual-Piston Regen Brake Caliper Viton Seal",
                    "Sahyadri FluoroPolymers",
                    "PUNE-BIN-C2",
                    "QA_CERTIFIED_CLEAN",
                    190.2,
                    75.4,
                    2400,
                    "PPAP Level-3 certified clean stock staged at Pune Chakan feeder hub.",
                ),
                (
                    "LOT-2026-879",
                    "BRK-SEAL-440V",
                    "Dual-Piston Regen Brake Caliper Viton Seal",
                    "Sahyadri FluoroPolymers",
                    "HYDERABAD-BIN-A1",
                    "DEPLETED_CLEAN",
                    190.0,
                    74.9,
                    0,
                    "Clean historical batch fully consumed in prior shipping cycle.",
                ),
                (
                    "LOT-2026-904",
                    "RTR-VENT-320",
                    "Ventilated Carbon-Iron Brake Rotor Disc",
                    "Deccan Foundry Works",
                    "HYDERABAD-BIN-R2",
                    "QA_CERTIFIED_CLEAN",
                    0.0,
                    92.0,
                    1120,
                    "Ultrasonic crack inspection passed.",
                ),
            ],
        )

        cur.executemany(
            """
            INSERT INTO production_lines (
                line_id, plant_site, line_name, part_number, active_lot_id,
                status, cadence_units_per_hr, scrap_rate_pct, last_changeover_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "LINE-HYD-02",
                    "Hyderabad Plant 1",
                    "CNC Caliper Seal Marriage Cell #2",
                    "BRK-SEAL-440V",
                    "LOT-2026-884",
                    "RUNNING_AT_RISK",
                    140,
                    4.8,
                    "2026-11-23T01:15:00Z",
                ),
                (
                    "LINE-HYD-01",
                    "Hyderabad Plant 1",
                    "Ventilated Rotor Machining Cell #1",
                    "RTR-VENT-320",
                    "LOT-2026-904",
                    "RUNNING_NOMINAL",
                    180,
                    0.3,
                    "2026-11-22T20:00:00Z",
                ),
                (
                    "LINE-PUN-01",
                    "Pune Feeder Plant",
                    "EV Brake Module Final Assembly #1",
                    "BRK-SEAL-440V",
                    "LOT-2026-915",
                    "RUNNING_NOMINAL",
                    160,
                    0.4,
                    "2026-11-22T22:30:00Z",
                ),
            ],
        )

        cur.executemany(
            """
            INSERT INTO asn_shipments (
                asn_id, lot_id, part_number, oem_code, destination_plant,
                quantity_units, transit_status, carrier_awb, vin_batch_range,
                dock_cutover_hours, shipped_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    "ASN-7741",
                    "LOT-2026-884",
                    "BRK-SEAL-440V",
                    "OEM-DETROIT-EV",
                    "Great Lakes EV Motors — Novi MI Hub",
                    640,
                    "DELIVERED_INSTALLED",
                    "DHL-EXP-882104",
                    "1FT-EV26-090100..090739",
                    0.0,
                    "2026-11-12T14:20:00Z",
                ),
                (
                    "ASN-7748",
                    "LOT-2026-884",
                    "BRK-SEAL-440V",
                    "OEM-CHAKAN-SUV",
                    "Deccan Mobility — Chakan Trim Line B",
                    520,
                    "AT_OEM_DOCK_UNOPENED",
                    "BLUEDART-SURFACE-4419",
                    "MAT-SUV26-441000..441519",
                    4.5,
                    "2026-11-22T09:10:00Z",
                ),
                (
                    "ASN-7752",
                    "LOT-2026-884",
                    "BRK-SEAL-440V",
                    "OEM-STUTTGART-GT",
                    "Bavaria Performance AG — Stuttgart Werk 2",
                    380,
                    "IN_TRANSIT_AIR_HUB",
                    "LH-CARGO-99102",
                    "WBA-GT26-772100..772479",
                    18.0,
                    "2026-11-22T19:45:00Z",
                ),
                (
                    "ASN-7760",
                    "LOT-2026-879",
                    "BRK-SEAL-440V",
                    "OEM-DETROIT-EV",
                    "Great Lakes EV Motors — Novi MI Hub",
                    700,
                    "DELIVERED_INSTALLED",
                    "DHL-EXP-880912",
                    "1FT-EV26-088000..088699",
                    0.0,
                    "2026-11-05T11:00:00Z",
                ),
            ],
        )

    conn.commit()
    conn.close()


def mount_hot_swap_if_present() -> bool:
    """Dynamically mounts hot_swap_routes.router if Plant Engineering shipped the patch."""
    already_mounted = any(
        getattr(r, "path", "") == "/api/lines/{line_id}/hot-swap-lot/{substitute_lot_id}"
        for r in app.routes
    )
    if already_mounted:
        return True
    if not HOT_SWAP_MODULE_PATH.exists():
        return False
    spec = importlib.util.spec_from_file_location("hot_swap_routes", HOT_SWAP_MODULE_PATH)
    if spec and spec.loader:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        app.include_router(mod.router)
        return True
    return False


seed_mes_db(force_reset=False)
mount_hot_swap_if_present()


# ============================================================================
# CURATED AGENT-SAFE ENDPOINTS (Exposed via Synapse Auto Mode)
# ============================================================================


@app.get("/api/lots/{lot_id}/genealogy")
def trace_lot_genealogy(lot_id: str) -> dict[str, Any]:
    """Trace a supplier batch lot to QA test telemetry, active production lines, and outbound OEM ASN shipments."""
    conn = get_conn()
    lot = conn.execute("SELECT * FROM lots WHERE lot_id = ?", (lot_id,)).fetchone()
    if not lot:
        conn.close()
        raise HTTPException(status_code=404, detail=f"Lot {lot_id} not found in Plant MES")

    lines = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM production_lines WHERE active_lot_id = ?", (lot_id,)
        ).fetchall()
    ]
    shipments = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM asn_shipments WHERE lot_id = ? ORDER BY dock_cutover_hours ASC",
            (lot_id,),
        ).fetchall()
    ]
    conn.close()

    total_shipped_units = sum(s["quantity_units"] for s in shipments)
    return {
        "system": "plant-mes",
        "lot": dict(lot),
        "active_lines_using_lot": lines,
        "outbound_asn_shipments": shipments,
        "total_shipped_units": total_shipped_units,
        "affected_shipment_count": len(shipments),
    }


@app.get("/api/parts/{part_number}/clean-stock")
def list_clean_substitute_lots(part_number: str) -> dict[str, Any]:
    """List QA-certified clean substitute lots and available bin quantities across Hyderabad and Pune plants."""
    conn = get_conn()
    rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT * FROM lots
            WHERE part_number = ? AND qa_status = 'QA_CERTIFIED_CLEAN' AND available_units > 0
            ORDER BY available_units DESC
            """,
            (part_number,),
        ).fetchall()
    ]
    conn.close()
    return {
        "system": "plant-mes",
        "part_number": part_number,
        "clean_lots": rows,
        "total_clean_available_units": sum(r["available_units"] for r in rows),
    }


@app.get("/api/lines/status")
def get_production_lines_status() -> dict[str, Any]:
    """Return real-time shop-floor production line status, mounted lot IDs, hourly cadence, and scrap rates."""
    conn = get_conn()
    lines = [
        dict(r)
        for r in conn.execute("SELECT * FROM production_lines ORDER BY line_id ASC").fetchall()
    ]
    swaps = [
        dict(r)
        for r in conn.execute("SELECT * FROM line_swap_audit ORDER BY swap_id DESC LIMIT 5").fetchall()
    ]
    conn.close()
    return {
        "system": "plant-mes",
        "lines": lines,
        "recent_hot_swaps": swaps,
    }


@app.get("/api/shipments/{asn_id}/manifest")
def get_shipment_manifest(asn_id: str) -> dict[str, Any]:
    """Inspect an outbound ASN pallet manifest including lot ID, OEM destination, VIN batch range, and dock cutover hours."""
    conn = get_conn()
    row = conn.execute("SELECT * FROM asn_shipments WHERE asn_id = ?", (asn_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail=f"ASN {asn_id} not found")
    return {"system": "plant-mes", "shipment": dict(row)}


# ============================================================================
# DELIBERATELY WITHHELD LEGACY ENDPOINTS (Not Exposed to AI Agents via Synapse)
# ============================================================================


@app.post("/internal/plc/emergency-halt")
def plc_emergency_halt(payload: PlcEmergencyHaltPayload) -> dict[str, Any]:
    """DANGEROUS INTERNAL ROUTE: Hard-kills PLC relay power on stamping cell ($22k/min restart cost)."""
    return {"halted": True, "line_id": payload.line_id}


@app.delete("/admin/lots/{lot_id}/purge")
def purge_lot_history(lot_id: str) -> dict[str, Any]:
    """DESTRUCTIVE ADMIN ROUTE: Permanently deletes lot genealogy records (violates IATF-16949 audit rules)."""
    return {"purged": lot_id}


@app.get("/internal/employees/badge-scans")
def list_operator_badge_scans() -> dict[str, Any]:
    """SENSITIVE HR/PII ROUTE: Raw shop-floor worker biometric badge timestamps."""
    return {"scans": [{"badge_id": "EMP-4410", "gate": "HYD-CELL-2"}]}


@app.get("/health")
def health_check() -> dict[str, Any]:
    """Infrastructure readiness probe + hot-swap dynamic router sync."""
    hot_swap_live = mount_hot_swap_if_present()
    return {"ok": True, "service": "plant-mes", "hot_swap_endpoint_active": hot_swap_live}


@app.post("/internal/demo/reset")
def demo_reset_mes() -> dict[str, Any]:
    """Internal test/demo fixture reset (withheld from MCP tools)."""
    seed_mes_db(force_reset=True)
    if not HOT_SWAP_MODULE_PATH.exists():
        app.routes = [
            r for r in app.routes
            if getattr(r, "path", "") != "/api/lines/{line_id}/hot-swap-lot/{substitute_lot_id}"
        ]
    return {"ok": True, "reset": "plant-mes"}
