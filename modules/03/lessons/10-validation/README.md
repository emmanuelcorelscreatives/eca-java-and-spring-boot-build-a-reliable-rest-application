# 10. Validation

[Course index](../../../../README.md)

## Learning objective

Reject invalid API payloads with a consistent, inspectable error response.

## Runnable continuation

Follow the [canonical app setup and run guide](../../../../inventory-service/README.md#setup-no-services-or-paid-resources-required), [canonical HTTP contract](../../../../inventory-service/docs/api-contract.md), and [exercises and solutions](../../../../inventory-service/docs/exercises.md) from `inventory-service/`
within the checkout. The older command handout below assumes localhost:8080
and another SKU; adapt the origin to your own loopback startup port and use
`PEN-01` for the canonical memory fixture. Use the current validation matrix
and [HttpContractTest](../../../../inventory-service/src/test/java/com/example/inventory/HttpContractTest.java)
as the solution reference, not an inferred result from the old command text.
The setup guide includes `curl.exe` and Windows wrapper correspondence.

## Materials

- [validation-demo-commands](resources/01-validation-demo-commands.txt) — Two invalid request examples; use the current origin and fixture noted above.

## Check your understanding

Malformed requests now receive predictable validation responses.

## Next lesson

Next, separate local, test, and deployment configuration.
