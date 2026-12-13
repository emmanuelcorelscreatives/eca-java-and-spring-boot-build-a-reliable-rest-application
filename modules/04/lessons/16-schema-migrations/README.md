# 16. Schema migrations

[Course index](../../../../README.md)

## Learning objective

Create and rerun versioned schema changes against an isolated PostgreSQL database.

## Runnable continuation

Follow the [PostgreSQL lab](../../../../inventory-service/docs/postgres.md#focused-checks-on-your-own-disposable-unix-socket-lab) from `inventory-service/` within the checkout.
Use its focused Linux setup with a new owned no-TCP cluster and two distinct
empty databases, explicitly selecting prior and clean names. Do not reuse a
populated fixture or invoke the later combined suite just for this lesson.
The older Docker/Flyway shell route below is separate from this app's opt-in
source layout and socket setup; do not run it as the current lab entrypoint.
The original V1/V2 SQL is preserved in the current
[migration directory](../../../../inventory-service/src/postgres/resources/db/migration); V3 and V4
are forward additions, not edits to V1/V2. Use the lab's current commands and
separate historical V1/V2 observations from later V3/V4 checks. Keep the original
verification record as a recording aid, adding current database names and V3/V4
history fields; its V1/V2-only headings are not the latest schema expectation.
Do not fill observed fields from expected results or infer backup/restore success.

## Materials

- [Schema migration practice files and commands](resources/01-Schema-migration-practice-files-and-commands.txt) — V1/V2 SQL and the earlier two-database commands; use the current lab for latest-version checks.
- [Migration verification record](resources/02-Migration-verification-record.txt) — Provide spaces to retain observations from the clean, upgrade, and rerun paths without supplying invented results.

## Check your understanding

The database schema can be created through recorded, repeatable changes.

## Next lesson

Next, keep inventory decrement and reservation creation in one transaction.
