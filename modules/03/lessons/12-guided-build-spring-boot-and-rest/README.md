# 12. Guided build: Spring Boot and REST

[Course index](../../../../README.md)

## Learning objective

Create runnable inventory and reservation endpoints backed by the Stage 1 rules.

## Runnable continuation

Use the complete project through the [canonical app setup and run guide](../../../../inventory-service/README.md#setup-no-services-or-paid-resources-required), [canonical HTTP contract](../../../../inventory-service/docs/api-contract.md), and [exercises and solutions](../../../../inventory-service/docs/exercises.md).
From the checkout root, `cd inventory-service`; build before using the guide's
packaged-jar run or optional [smoke check](../../../../inventory-service/scripts/smoke.py).
The older multi-file API example below has a different rule API and wiring;
it is not a class-by-class replacement for the current interdependent app.
Its success requests remain useful shapes, but use your actual loopback port
instead of fixed 8080, and follow the returned Location. The guide preserves
Windows `curl.exe` and wrapper instructions. Memory restart resets stock;
it does not demonstrate durable recovery.

## Materials

- [Runnable inventory API example](resources/01-Runnable-inventory-API-example.txt) — Earlier standalone Maven project for comparison with the current wiring.
- [Successful-path commands](resources/02-Successful-path-commands.txt) — Run the service and inspect the inventory, creation, and reservation retrieval responses.
- [Framework reference notes](resources/03-Framework-reference-notes.txt) — Official documentation supporting the example’s framework and build choices.

## Check your understanding

The Java rules are available through working REST endpoints.

## Next lesson

Next, test the documented contract against invalid requests.
