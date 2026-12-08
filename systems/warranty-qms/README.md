# Apex Drivetrain — OEM Warranty & QMS ERP (`systems/warranty-qms`)

Legacy Corporate Quality Management System & Field Warranty ERP (FastAPI + SQLite) serving Novi, MI and global OEM accounts.

## Curated Read Endpoints Exposed via Synapse Auto Mode (4 of 9)
- `GET /api/warranty/by-shipment/{asn_id}` — Dealer warranty claims, DTC codes, NHTSA TREAD safety flags, and repair cost for an ASN shipment.
- `GET /api/contracts/oem/{oem_code}/sla` — OEM contractual line-stop penalty ($/hr), unit containment reserve, and NHTSA reporting SLA.
- `GET /api/qms/holds` — Active QMS containment holds, 8D SCAR IDs, and SHA-256 audit hashes.
- `GET /api/warranty/summary/trending-dtcs` — Spiking diagnostic trouble codes across OEM fleets.

## Composed Guarded Workflow Tool (Synapse Custom Mode)
- `execute_containment_workflow_server.py` — Composes `validate_asn_exposure`, `compute_financial_reserve`, `draft_supplier_scar_8d`, and `register_containment_hold` from `qms_operations.py` into a single atomic, idempotent tool. `confirm=False` previews the reserve and issues a one-time approval token. `confirm=True` writes a hold only when that token is presented.

## Withheld Legacy Endpoints (Least-Privilege Governance)
- `POST /internal/qms/quarantine-asn` — Unguarded mutation (replaced by Custom `confirm: bool` workflow).
- `POST /internal/credit-memo/wire` — Raw ERP treasury wire endpoint.
- `GET /internal/vin-owners/pii` — Retail vehicle owner PII (NHTSA privacy boundary).
- `GET /health` & `POST /internal/demo/reset` — Infrastructure & test fixture endpoints.
