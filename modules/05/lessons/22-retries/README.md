# 22. Retries

[Course index](../../../../README.md)

## Learning objective

Configure a bounded retry for a transient failure without duplicating a committed reservation.

## Runnable continuation

Use the [private PostgreSQL reliability lab](../../../../inventory-service/docs/reliability.md)
for the real API/database exercises, explicit policies, bounded tests and
expected checks. Preserve observations and do not treat expectations as evidence.

## Materials

No separate downloadable resource is attached to this lesson in the saved curriculum. Follow the lesson and the surrounding module materials.

## Check your understanding

Transient retries are limited and do not silently repeat a completed reservation.

## Next lesson

Next, define how the service behaves when an external dependency is slow or unavailable.
