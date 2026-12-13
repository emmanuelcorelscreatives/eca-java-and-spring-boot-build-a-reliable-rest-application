# 14. JPA entities

[Course index](../../../../README.md)

## Learning objective

Map inventory, reservation, and audit relationships to persistence entities.

## Runnable continuation

Follow the [PostgreSQL lab](../../../../inventory-service/docs/postgres.md#focused-checks-on-your-own-disposable-unix-socket-lab) from `inventory-service/` within the checkout;
its focused setup is an ordinary-account Linux Unix-socket lab, not a Windows
PowerShell command sequence. Compare the current
[entity sources](../../../../inventory-service/src/postgres/java/com/example/inventory/persistence)
and the lab's entity table with the migrations: `available_quantity`,
`requested_quantity` and `audit_event` are the actual names; owner scope is a
later forward addition. The older multi-entity example below uses incompatible
names such as `on_hand`; do not paste its sources or POM over the current app.
Keep Windows build correspondence in the [canonical app setup and run guide](../../../../inventory-service/README.md#setup-no-services-or-paid-resources-required) separate from this Linux lab.

## Materials

- [Persistence entity source files](resources/01-Persistence-entity-source-files.txt) — Earlier Maven and Java mapping example; compare its fields with the current schema above.

## Check your understanding

The service has a persistence model for stock, reservations, and audit relationships.

## Next lesson

Next, retrieve the data the service needs without unbounded queries.
