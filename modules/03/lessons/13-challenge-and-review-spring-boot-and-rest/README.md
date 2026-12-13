# 13. Challenge and review: Spring Boot and REST

[Course index](../../../../README.md)

## Learning objective

Verify that the documented API contract matches responses and rejects invalid requests predictably.

## Runnable continuation

Use the [canonical app setup and run guide](../../../../inventory-service/README.md#setup-no-services-or-paid-resources-required), [canonical HTTP contract](../../../../inventory-service/docs/api-contract.md), and [exercises and solutions](../../../../inventory-service/docs/exercises.md) from `inventory-service/`
within the checkout. Keep the comparison worksheet below and fill expected
fields from the canonical contract, observed fields only from your own responses.
The older request collection's `GET /api/inventory` is not a memory-baseline
route: use `GET /api/inventory/PEN-01` there. The list route is PostgreSQL-only.
Replace assumed localhost:8080 with your actual loopback origin, use the
current rejection matrix, and follow returned Location. Retain the guide's
Windows correspondence rather than treating Bash pipelines as PowerShell.

## Materials

- [Stage 2 contract comparison worksheet](resources/01-Stage-2-contract-comparison-worksheet.txt) — Record the documented contract, actual responses, discrepancies, and rerun evidence without inventing observed results.
- [Reservation contract review requests](resources/02-Reservation-contract-review-requests.txt) — Provide repeatable sample requests for the primary Linux shell demonstration.

## Check your understanding

The endpoints have a checked contract, including predictable rejection of invalid input.

## Next lesson

Next, map inventory, reservations, and audit relationships for persistence.
