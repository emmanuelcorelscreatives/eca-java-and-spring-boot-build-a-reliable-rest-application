# 19. Challenge and review: Persistence and migrations

[Course index](../../../../README.md)

## Learning objective

Demonstrate that a failed reservation write cannot commit a stock reduction without a matching reservation.

## Runnable continuation

Follow the [private persistence exercise](../../../../inventory-service/docs/postgres.md#lessons-1719--observe-transaction-persistence-and-rollback)
and its focused setup. Use the same driver’s fault phase in a new owned run, recording the flush witness, unchanged committed state, cleanup and later new success. Allow about 75 additional practice minutes.

## Materials

No separate downloadable resource is attached to this lesson in the saved curriculum. Follow the lesson and the surrounding module materials.

## Check your understanding

A failed write has been checked against the stock-and-reservation consistency rule.

## Next lesson

Next, compare locking approaches for requests that compete for the same stock.
