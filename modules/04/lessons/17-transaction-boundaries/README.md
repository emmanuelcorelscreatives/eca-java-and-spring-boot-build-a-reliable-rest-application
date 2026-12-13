# 17. Transaction boundaries

[Course index](../../../../README.md)

## Learning objective

Make inventory decrement and reservation creation succeed or fail atomically.

## Runnable continuation

Follow the [PostgreSQL lab](../../../../inventory-service/docs/postgres.md#focused-checks-on-your-own-disposable-unix-socket-lab) from `inventory-service/` within the checkout.
The current [PostgresInventoryService](../../../../inventory-service/src/postgres/java/com/example/inventory/persistence/PostgresInventoryService.java)
uses `TransactionTemplate` (`REQUIRES_NEW`, READ COMMITTED) around one attempt;
flush is not commit. The older proxied `@Transactional` service and mocked
reservation-insert probe below are separate conceptual examples, not the
current implementation or proof of a real database insert failure.
The focused lab's [verification driver](../../../../inventory-service/scripts/postgres/verify.py)
uses the disposable [insert-fault trigger](../../../../inventory-service/scripts/postgres/reject-insert.sql)
and [fault removal](../../../../inventory-service/scripts/postgres/remove-fault.sql) to compare committed
state after rollback. Follow the lab's new-fixture Linux socket prerequisites,
expected-versus-observed distinctions and cleanup, not the old table names.
This is reservation atomicity, not backup/restore acceptance.

## Materials

- [Reservation transaction boundary](resources/01-Reservation-transaction-boundary.txt) — Earlier proxy-based example of the two-write service boundary.
- [PostgreSQL rollback probe](resources/02-PostgreSQL-rollback-probe.txt) — Earlier probe with a mocked reservation repository; use the real insert-fault lab above for this checkout.

## Check your understanding

A reservation write failure need not leave a committed stock decrement.

## Next lesson

Next, connect the migrated database to the complete reservation workflow.
