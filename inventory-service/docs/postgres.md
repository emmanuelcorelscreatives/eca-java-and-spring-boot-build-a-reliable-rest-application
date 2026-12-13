# Lessons 14–19: PostgreSQL persistence lab

The default Maven build remains the Stage 1–2 in-memory reference. This lab
adds a separate, opt-in PostgreSQL build and runtime profile. It uses the same
HTTP controller, validated request DTO, pure stock rule, and response records.
No cloud, Docker daemon, open database port, or shared database is needed.

## Start here (Linux practice workstation)

1. Use a short local checkout path with no single quote or newline in the path,
   so the PostgreSQL socket filename fits the OS limit. Use an ordinary
   unprivileged learner account, JDK 21 (`JAVA_HOME`), Python 3, and locally
   available PostgreSQL server/client tools (`initdb`, `pg_ctl`, `createdb`,
   `psql`, `pg_config`; verified on PostgreSQL 16). `PG_BINDIR` may select the
   server bin directory. Do not run this against an existing cluster. The
   project does not install PostgreSQL or start a system service.
2. Use the focused components below for the persistence exercise alone. The
   `lab.py` wrapper is the later [unified testing suite](testing.md): it creates
   a new local cluster and three generated database names, and also runs
   reliability, security and an offline negative control. Do not select it
   just to repeat a successful persistence run. Neither route requires an
   existing server. Use dependencies already available in the learner environment
   when working offline; if prerequisites are missing, do the receipt walkthrough.
3. A red, skipped or timed-out check is not acceptance. Retain its private
   evidence and distinguish setup, migration, request and cleanup failures.
   Never reset or repurpose an older completed or partial fixture.

### Focused checks on your own disposable Unix-socket lab

Use a **new** owned private cluster, no TCP listener, owner-only socket parent,
local trust only within that private directory and host authentication rejected.
The [variation setup](lesson25-variation.md#setup-ordinary-learner-account-linux)
shows how to provision and stop that cluster; use only its cluster setup for
this lab, not its variation driver. Before any command below, check ownership,
no other clients or producers, free resources, and the exact socket/database
mapping. Use learner-owned **empty, distinct** databases for the prior migration
and fresh HTTP exercises. The cluster is caller-managed; the packaged driver
only stops its own app processes. Keep the database and logs after shutdown.

From `inventory-service/`, select the two newly reserved names explicitly:

```sh
export INVENTORY_PG_VERIFY=private-socket
export INVENTORY_PG_SOCKET=/your/private/socket/.s.PGSQL.5432
export INVENTORY_TEST_PRIOR_DB=your_new_empty_prior_db
export INVENTORY_TEST_CLEAN_DB=your_new_empty_clean_db
./mvnw -B -ntp -Ppostgres -Dtest=PostgresMigrationTest clean verify
python3 -B scripts/postgres/verify.py NEW_EVIDENCE_DIRECTORY
```

The Maven command runs the focused prior-version test and packages the opt-in
artifact. Check its actual test result; missing private opt-in skips it. The
socket is the full absolute **file**, not the directory (which `psql -h` uses).
The standalone defaults are `inventory_prior` and `inventory_clean`; do not
accidentally select retained fixtures. The packaged driver requires an unused
evidence directory, assertions enabled (no `-O`), and an empty public schema.
It runs both L18 and L19 phases in one new fixture. Read the success/restart
section for L18 and the controlled failure section for L19. Do not run the
script again on its populated database. The commands are learner instructions,
not evidence of independent setup on another machine.

For manual app exploration, in a separate **disposable** database set
`INVENTORY_PG_DATABASE`, `INVENTORY_PG_USER` and the socket file as above (the
optional password is supplied privately only if your lab requires it). Run:

```sh
java -jar target/inventory-service-0.1.0-SNAPSHOT.jar --spring.profiles.active=postgres
```

The JDBC URL's host token is only a placeholder: the configured socket factory
opens the Unix socket rather than TCP. Flyway applies the schema, validates the
migration history, and does not seed or reset data. On an empty, migrated
manual lab database, apply `scripts/postgres/fresh-fixture.sql` with `psql -X`
using that exact private socket directory, user and database. Do not run it
again against a populated database. Use the HTTP port printed by your own app;
see the [canonical contract](api-contract.md). Use `--spring.profiles.active=memory`
if running the PostgreSQL-enabled artifact without a database. Use `clean`
when alternating Maven builds so compiled outputs from different profiles do
not mix.

## Lesson 14 — reconcile JPA with migrations

V1 and V2 are the saved lesson 16 SQL, not ORM-generated DDL. Compare them to
`src/postgres/java/com/example/inventory/persistence/`:

| Entity | SQL identity and fields | Reconciliation |
|---|---|---|
| `InventoryItemEntity` | `inventory_item`, identity `id`, unique `sku`, `available_quantity`, `version` | `available` maps to `available_quantity`, not `on_hand`; `@Version` maps V1's existing column |
| `ReservationEntity` | `reservation`, `inventory_item_id` FK, `customer_id` (128), `requested_quantity`, `created_at` | Lazy item relation, `Instant` timestamps; V1 has no `status` column; `local-learner` is synthetic, not authentication |
| `AuditEventEntity` | `audit_event`, `reservation_id` FK, `event_type` (64), `created_at` | V2 is not `reservation_audit`/`occurred_at`; one `CREATED` event for each new success; no fabricated legacy events |

**Check:** Hibernate starts with `ddl-auto=validate`; Flyway remains the sole
schema author and `clean` is disabled. Explain why database entities are not
serialized directly and why values are mapped inside the service transaction.

## Lesson 15 — bound a read

Implement the projection in `InventoryJpaRepository.boundedRows`; use stable
ID ordering and `PageRequest.of(0, 20)` in `PostgresInventoryService`. The
PostgreSQL-only `GET /api/inventory` returns an array with only `sku` and
`available`. The test fixture has 25 rows; expect 20 starting at `PEN-01` and
ending at `FIX-19`. This is a first slice, not the total; the original three
REST routes and the memory profile are unchanged.

## Lesson 16 — migrate from both starting points

Compare empty-to-latest with V1-to-latest. The JUnit upgrade test runs **real
Flyway** targeted at V1, verifies history `1` and absence of `audit_event`,
applies `prior-fixture.sql`, upgrades to V2, and validates. Expect V2 history
`1,2`, then the forward V3 request-identity table and V4 owner scope (`1,2,3,4`),
a single linked synthetic legacy key inserted at V3 and preserved by V4,
the original `PEN-01` at stock 8/version 1 and its reservation of 2,
zero audit rows for the legacy reservation, and a migration rerun applying
zero scripts. The fresh database should also show history `1,2,3,4`. V2 defines both
indexes; the packaged driver checks history and table presence, not index use.
The original Stage 3 run observed V1/V2. A later regression observed V3 even
though its console summary still said V1+V2. The later combined reference
observed fresh V4 and the separate staged V1→V4 upgrade above. An existing
populated V3→V4 security run is different evidence (see the security guide).
Never edit an applied migration to resolve a checksum mismatch;
investigate what was applied first.

## Lessons 17–19 — observe transaction, persistence, and rollback

1. Follow `PostgresInventoryService.reserve`: read and apply the shared rule,
   flush the stock update, insert reservation, then insert the audit event.
   The current reservation write uses `TransactionTemplate` around one attempt
   (`REQUIRES_NEW`, READ COMMITTED). The earlier lesson’s proxy example is a
   conceptual boundary, not the current implementation. The first flush is
   not a commit; the success is returned only after the transaction completes.
2. On seeded fresh DB, reserve three: expect 201 and a numeric reservation ID
   in both body and Location. Fetch the same reservation. SQL state
   (stock:version:reservations:audit events) is `7:1:1:1`. Malformed, missing,
   invalid, unknown and shortage requests must not change stock. Restart the
   **app** without reseeding; the same reservation and stock7 should survive.
   The driver checks the initial ten in the list and SQL, not a separate fresh item GET.
3. Explain where to inject an insert failure after stock SQL. Compare with the
   disposable test-only `reject-insert.sql`: a real BEFORE INSERT trigger sees
   stock 6 in the same transaction then raises SQLSTATE `P2019`. The HTTP call
   returns 500; the driver specifically checks that the response lacks the
   fixture SQLSTATE and trigger message, while the private log identifies
   the intended failure. `P2018` means the expected internal stock check
   was not met; it is not evidence for this `P2019` experiment. A separate
   `psql` connection sees committed
   `7:1:1:1` and the first reservation still exists. This test is not wrapped
   in a test transaction, and doesn't fake or hide the stock UPDATE.
4. Remove the fault trigger with `remove-fault.sql` (the runner does this in
   `finally`). Send a new practice request for one: 201 and committed
   `6:2:2:2`. PostgreSQL sequences can skip IDs after failed writes; do not
   assert contiguous IDs. This independent test request is not a production
   retry strategy or a demonstration of idempotency. The driver captures the
   new Location but does not follow it in this final phase; a new read would
   be an additional observation. Allocate about 75 additional practice minutes
   for the L19 prediction/run, discrepancy review and cleanup handover.

For submission, retain the tool versions, revisions, both histories, fixture
counts, HTTP exchanges, and before/after committed state. Label failures and
reruns with their actual outcomes. Reference solutions are the entities,
repositories, service, migrations and supplied tests. This lab does not prove
multi-instance concurrency behavior, an optimistic-vs-pessimistic comparison,
retry/idempotency, authenticated ownership, deployed security, backup restore,
or full-capstone acceptance.

## Continue with lessons 20–25

The [reliability continuation](reliability.md) adds V3 without modifying V1/V2,
actual optimistic/pessimistic boundaries, durable optional request keys, bounded
known-aborted-transaction retries and a controlled loopback dependency. The lab
runner now verifies that continuation in its own third disposable database.

The [session-security continuation](security.md) adds V4 and verifies populated
legacy keys in the owned reliability database; do not discard old receipts.

The ordinary-user lab wrapper now delegates to the [unified testing suite](testing.md),
which reserves unpredictable database names instead of fixed shared names. Each
manual component retains earlier defaults for standalone use; supply only your
own private fixtures, or use the suite to manage the names and exact evidence.
