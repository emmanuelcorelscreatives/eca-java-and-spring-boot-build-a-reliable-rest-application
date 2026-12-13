# 18. Guided build: Persistence and migrations

[Course index](../../../../README.md)

## Learning objective

Replace in-memory reservation storage with a PostgreSQL-backed workflow and repeatable migrations.

## Runnable continuation

Follow the [private persistence exercise](../../../../inventory-service/docs/postgres.md#lessons-1719--observe-transaction-persistence-and-rollback)
and its focused setup. Use the fresh/first-commit and app-restart phases. Keep the separate prior migration history; do not treat a fresh migration as an upgrade.

## Materials

No separate downloadable resource is attached to this lesson in the saved curriculum. Follow the lesson and the surrounding module materials.

## Check your understanding

Reservations now persist through a repeatable database setup.

## Next lesson

Next, force a write failure and check that inventory remains consistent.
