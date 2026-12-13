# 9. Routing and serialization

[Course index](../../../../README.md)

## Learning objective

Specify inventory and reservation resource routes with request and response JSON shapes.

## Runnable continuation

Use the [canonical HTTP contract](../../../../inventory-service/docs/api-contract.md) with the [canonical app setup and run guide](../../../../inventory-service/README.md#setup-no-services-or-paid-resources-required).
Work in `inventory-service/` from the checkout root. The older contract draft
below uses `itemId`, `PEN-001`, string reservation IDs and `status`; it is not
the current app contract. Current requests use `sku` and `quantity`, the memory
fixture is `PEN-01`, and reservation IDs are numeric. Compare against the
canonical response shapes rather than copying the old draft into the app.
Use your startup log's loopback port, not an assumed 8080.

## Materials

- [docs/api-contract.md](resources/01-docs-api-contract.md) — Earlier contract draft for comparison with the canonical routes and responses above.

## Check your understanding

Clients have a defined route and JSON shape for each planned resource.

## Next lesson

Next, make invalid payloads fail in a consistent way.
