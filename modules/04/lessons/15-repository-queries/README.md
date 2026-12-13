# 15. Repository queries

[Course index](../../../../README.md)

## Learning objective

Define a repository query that returns a bounded inventory or reservation projection.

## Runnable continuation

Follow the [PostgreSQL lab](../../../../inventory-service/docs/postgres.md#focused-checks-on-your-own-disposable-unix-socket-lab) from `inventory-service/` within the checkout.
The solution is [InventoryJpaRepository.boundedRows](../../../../inventory-service/src/postgres/java/com/example/inventory/persistence/InventoryJpaRepository.java)
with stable ID ordering and `PageRequest.of(0, 20)` in
[PostgresInventoryService](../../../../inventory-service/src/postgres/java/com/example/inventory/persistence/PostgresInventoryService.java).
The opt-in PostgreSQL route is `GET /api/inventory`, returning only `sku` and
`available`; the 25-row lab fixture expects the first 20, not a total count.
The older standalone projection below differs in schema, DTO and route
(`/inventory`); it is not a current source replacement. Use the lab's Linux
socket setup and actual loopback port, not an assumed 8080.

## Materials

- [Bounded inventory read example](resources/01-Bounded-inventory-read-example.txt) — Earlier example of a record, bounded query, and list route.

## Check your understanding

Repository reads now return focused, bounded results.

## Next lesson

Next, make database schema changes repeatable.
