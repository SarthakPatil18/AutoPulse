# Apex Drivetrain — Plant MES API (`systems/plant-mes`)

Legacy shop-floor Manufacturing Execution System (FastAPI + SQLite) serving Hyderabad Plant 1 and Pune Feeder Plant.

## Curated Endpoints Exposed via Synapse Auto Mode (4 of 9)
- `GET /api/lots/{lot_id}/genealogy` — Trace raw elastomer/metal lot across active lines and outbound ASN shipments.
- `GET /api/parts/{part_number}/clean-stock` — Query QA-certified clean substitute lots across plant bins.
- `GET /api/lines/status` — Live production cell cadence, mounted lot, and scrap rate.
- `GET /api/shipments/{asn_id}/manifest` — Outbound ASN pallet manifest, carrier AWB, VIN batch range, and dock cutover hours.

## Live Update Endpoint (`synapse build --discover`)
- `POST /api/lines/{line_id}/hot-swap-lot/{substitute_lot_id}` — Added live during incident remediation so contaminated lots can be hot-swapped off CNC cells without a line-stop.

## Withheld Legacy Endpoints (Least-Privilege Governance)
- `POST /internal/plc/emergency-halt` — Raw PLC power kill switch ($22k/min restart penalty).
- `DELETE /admin/lots/{lot_id}/purge` — Destructive genealogy wipe (violates IATF-16949 traceability).
- `GET /internal/employees/badge-scans` — Worker biometric badge PII.
- `GET /health` & `POST /internal/demo/reset` — Infrastructure & test fixture endpoints.
