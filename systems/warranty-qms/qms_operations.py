"""
Internal Quality Management System (QMS) & Supplier Corrective Action (SCAR) Python Operations.

These granular internal Python functions are composed by Synapse Custom Mode into a single
guarded, idempotent MCP workflow tool (`execute_containment_workflow`) with a mandatory
`confirm: bool = False` dry-run safety gate before mutating ERP records.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("WARRANTY_QMS_DB", str(BASE_DIR / "warranty_qms.db")))


def get_qms_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def validate_asn_exposure(asn_ids: list[str]) -> dict[str, Any]:
    """
    Validate ASN shipment exposure against OEM SLA contracts and existing containment holds.

    Returns dict with keys: valid_asns, already_contained_asns, oem_exposures, total_active_claims, total_tread_flags.
    """
    conn = get_qms_conn()
    valid_asns: list[str] = []
    already_contained: list[str] = []
    oem_exposures: list[dict[str, Any]] = []
    total_claims = 0
    total_tread = 0

    for raw_asn in asn_ids:
        asn_id = raw_asn.strip().upper()
        if not asn_id:
            continue
        existing = conn.execute(
            "SELECT hold_id FROM containment_holds WHERE asn_ids_json LIKE ?",
            (f'%"{asn_id}"%',),
        ).fetchone()
        if existing:
            already_contained.append(asn_id)

        claims = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM warranty_claims WHERE asn_id = ?", (asn_id,)
            ).fetchall()
        ]
        oem_map = conn.execute(
            "SELECT * FROM asn_oem_registry WHERE asn_id = ?", (asn_id,)
        ).fetchone()
        if oem_map:
            valid_asns.append(asn_id)
            contract = dict(
                conn.execute(
                    "SELECT * FROM oem_sla_contracts WHERE oem_code = ?",
                    (oem_map["oem_code"],),
                ).fetchone()
            )
            tread_count = sum(1 for c in claims if c["nhtsa_tread_flag"] == 1)
            claim_cost = sum(c["dealer_repair_usd"] for c in claims)
            total_claims += len(claims)
            total_tread += tread_count
            oem_exposures.append(
                {
                    "asn_id": asn_id,
                    "oem_code": oem_map["oem_code"],
                    "oem_name": contract["oem_name"],
                    "units_in_shipment": oem_map["billed_units"],
                    "active_claim_count": len(claims),
                    "nhtsa_tread_flags": tread_count,
                    "claimed_repair_usd": round(claim_cost, 2),
                    "sla_line_stop_penalty_per_hr_usd": contract["line_stop_penalty_per_hr_usd"],
                    "containment_unit_reserve_usd": contract["containment_unit_reserve_usd"],
                    "nhtsa_reporting_window_hrs": contract["nhtsa_reporting_window_hrs"],
                }
            )

    conn.close()
    return {
        "valid_asns": valid_asns,
        "already_contained_asns": already_contained,
        "oem_exposures": oem_exposures,
        "total_active_claims": total_claims,
        "total_tread_flags": total_tread,
    }


def compute_financial_reserve(oem_exposures: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Calculate containment financial reserve and prevented OEM line-stop penalty exposure.

    Returns dict with keys: total_units_covered, total_containment_reserve_usd, prevented_8h_sla_penalty_usd, net_savings_usd.
    """
    total_units = sum(item["units_in_shipment"] for item in oem_exposures)
    reserve_usd = sum(
        item["units_in_shipment"] * item["containment_unit_reserve_usd"]
        for item in oem_exposures
    )
    # Preventing an uncontained 8-hour OEM line stop across exposed accounts
    prevented_sla_usd = sum(
        item["sla_line_stop_penalty_per_hr_usd"] * 8.0 for item in oem_exposures
    )
    return {
        "total_units_covered": total_units,
        "total_containment_reserve_usd": round(reserve_usd, 2),
        "prevented_8h_sla_penalty_usd": round(prevented_sla_usd, 2),
        "net_savings_usd": round(prevented_sla_usd - reserve_usd, 2),
    }


def draft_supplier_scar_8d(
    lot_id: str, substitute_lot_id: str, reason: str, total_units: int
) -> dict[str, Any]:
    """
    Draft an IATF-16949 8D Supplier Corrective Action Request (SCAR) dossier.

    Returns dict with keys: scar_id, standard, lot_id, substitute_lot_id, d3_containment_summary, status.
    """
    digest = hashlib.sha256(f"{lot_id}:{substitute_lot_id}:{total_units}".encode()).hexdigest()[:6].upper()
    scar_id = f"SCAR-8D-{digest}"
    return {
        "scar_id": scar_id,
        "standard": "IATF-16949 / AIAG-8D",
        "lot_id": lot_id,
        "substitute_lot_id": substitute_lot_id,
        "d3_containment_summary": (
            f"Quarantine {total_units} outbound units tied to {lot_id}; authorize clean replacement "
            f"dispatch from certified lot {substitute_lot_id}. Root cause: {reason}"
        ),
        "status": "ISSUED_MANDATORY_24H_RESPONSE",
    }


def register_containment_hold(
    asn_ids: list[str],
    lot_id: str,
    substitute_lot_id: str,
    reason: str,
    reserve_usd: float,
    scar_id: str,
) -> dict[str, Any]:
    """
    Persist an immutable containment hold and SCAR record into QMS SQLite ledger.

    Returns dict with keys: hold_id, scar_id, created_utc, audit_sha256, asn_ids, reserve_usd.
    """
    conn = get_qms_conn()
    cur = conn.cursor()
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    sorted_asns = sorted(asn_ids)
    payload_str = f"{json.dumps(sorted_asns)}|{lot_id}|{substitute_lot_id}|{reserve_usd:.2f}"
    audit_sha = hashlib.sha256(payload_str.encode()).hexdigest()
    hold_id = f"HOLD-{audit_sha[:8].upper()}"

    existing = cur.execute(
        "SELECT * FROM containment_holds WHERE hold_id = ?", (hold_id,)
    ).fetchone()
    if existing:
        conn.close()
        return {
            "idempotent_conflict": True,
            "error_code": "ALREADY_CONTAINED",
            "hold_id": existing["hold_id"],
            "scar_id": existing["scar_id"],
            "created_utc": existing["created_utc"],
            "audit_sha256": existing["audit_sha256"],
            "message": f"Containment {hold_id} already committed — duplicate reserve prevented.",
        }

    cur.execute(
        """
        INSERT INTO containment_holds (
            hold_id, scar_id, lot_id, substitute_lot_id, asn_ids_json,
            reason, reserve_usd, status, audit_sha256, created_utc
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            hold_id,
            scar_id,
            lot_id,
            substitute_lot_id,
            json.dumps(sorted_asns),
            reason,
            reserve_usd,
            "CONTAINMENT_ACTIVE",
            audit_sha,
            now_utc,
        ),
    )
    conn.commit()
    conn.close()
    return {
        "idempotent_conflict": False,
        "hold_id": hold_id,
        "scar_id": scar_id,
        "asn_ids": sorted_asns,
        "lot_id": lot_id,
        "substitute_lot_id": substitute_lot_id,
        "reserve_usd": reserve_usd,
        "status": "CONTAINMENT_ACTIVE",
        "audit_sha256": audit_sha,
        "created_utc": now_utc,
    }


# Operator gate: a dry-run issues a one-time token. confirm=True mutates only when
# that token is presented and still matches this payload. Tokens live in the QMS
# database so a copilot MCP reload between preview and approval does not drop them.
APPROVAL_TTL_SECONDS = 3600


def containment_fingerprint(
    asn_ids: list[str],
    lot_id: str,
    substitute_lot_id: str,
    reserve_usd: float,
) -> str:
    """Stable digest of the exact containment payload a dry-run authorized."""
    normalized = sorted(item.strip().upper() for item in asn_ids if item and item.strip())
    payload = f"{json.dumps(normalized)}|{lot_id.strip()}|{substitute_lot_id.strip()}|{reserve_usd:.2f}"
    return hashlib.sha256(payload.encode()).hexdigest()


def _ensure_approval_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS containment_approval_tokens (
            token TEXT PRIMARY KEY,
            fingerprint TEXT NOT NULL,
            expires_at REAL NOT NULL,
            consumed INTEGER NOT NULL DEFAULT 0
        )
        """
    )


def issue_containment_approval(fingerprint: str, ttl_seconds: int = APPROVAL_TTL_SECONDS) -> dict[str, Any]:
    """Persist a single-use approval token for one dry-run fingerprint."""
    token = f"APPR-{secrets.token_hex(16).upper()}"
    now = time.time()
    expires_at = now + ttl_seconds
    conn = get_qms_conn()
    _ensure_approval_schema(conn)
    conn.execute(
        "DELETE FROM containment_approval_tokens WHERE expires_at <= ?",
        (now,),
    )
    conn.execute(
        """
        INSERT INTO containment_approval_tokens (token, fingerprint, expires_at, consumed)
        VALUES (?, ?, ?, 0)
        """,
        (token, fingerprint, expires_at),
    )
    conn.commit()
    conn.close()
    expires_utc = datetime.fromtimestamp(expires_at, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "approval_token": token,
        "approval_expires_utc": expires_utc,
        "approval_expires_in_sec": ttl_seconds,
    }


def consume_containment_approval(token: str, fingerprint: str) -> str:
    """
    Atomically consume a token when it matches `fingerprint`.

    Returns one of: ok, missing, expired, consumed, mismatch.
    """
    if not token or not str(token).strip():
        return "missing"
    now = time.time()
    conn = get_qms_conn()
    _ensure_approval_schema(conn)
    row = conn.execute(
        "SELECT fingerprint, expires_at, consumed FROM containment_approval_tokens WHERE token = ?",
        (token.strip(),),
    ).fetchone()
    if row is None:
        conn.close()
        return "missing"
    if int(row["consumed"]) == 1:
        conn.close()
        return "consumed"
    if float(row["expires_at"]) <= now:
        conn.close()
        return "expired"
    if row["fingerprint"] != fingerprint:
        conn.close()
        return "mismatch"
    cur = conn.execute(
        """
        UPDATE containment_approval_tokens
        SET consumed = 1
        WHERE token = ? AND consumed = 0 AND fingerprint = ? AND expires_at > ?
        """,
        (token.strip(), fingerprint, now),
    )
    conn.commit()
    changed = cur.rowcount
    conn.close()
    return "ok" if changed == 1 else "consumed"
