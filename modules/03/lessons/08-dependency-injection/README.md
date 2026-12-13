# 8. Dependency injection

[Course index](../../../../README.md)

## Learning objective

Wire controller, service, and repository responsibilities with explicit dependencies.

## Runnable continuation

Start with the [canonical app setup and run guide](../../../../inventory-service/README.md#setup-no-services-or-paid-resources-required) and [exercises and solutions](../../../../inventory-service/docs/exercises.md), working in `inventory-service/`
from the checkout root. Trace constructor injection from
[InventoryController](../../../../inventory-service/src/main/java/com/example/inventory/InventoryController.java)
to [InventoryOperations](../../../../inventory-service/src/main/java/com/example/inventory/InventoryOperations.java):
the default [InventoryService](../../../../inventory-service/src/main/java/com/example/inventory/InventoryService.java)
is selected outside the `postgres` profile; the opt-in
[PostgresInventoryService](../../../../inventory-service/src/postgres/java/com/example/inventory/persistence/PostgresInventoryService.java)
implements the same boundary. The standalone example below illustrates injection,
but is not a second app to copy over the coherent project. PostgreSQL setup is
separate; do not add a database just for this wiring exercise.

## Materials

- [Dependency-injection example files](resources/01-Dependency-injection-example-files.txt) — A small standalone Maven example of constructor injection. Spring’s documentation supports the constructor-injection and component-scanning pattern; its Maven documentation supports the web starter and run command. ([docs.spring.io](https://docs.spring.io/spring-boot/reference/using/spring-beans-and-dependency-injection.html?utm_source=openai))

## Check your understanding

The application’s components have clear responsibilities and dependencies.

## Next lesson

Next, define the routes and JSON representations clients will use.
