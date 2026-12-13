# Lessons 20–25 — concurrency and reliability (PostgreSQL opt-in)

Continue from the [private PostgreSQL setup](postgres.md), not from a mocked
repository. Build with `-Ppostgres`; runtime profile is `postgres`. The default
in-memory build remains the Stage 1–2 baseline, **not** a distributed guarantee.
Everything here is synthetic local practice; no authentication or public service.

## Run the actual checks

Use a short-path Linux checkout under an ordinary learner account with JDK21
(`JAVA_HOME` set), Python3 and locally available PostgreSQL16+ server/client tools.
From `inventory-service`, choose the entrypoint by scope:

- **Module 5 only:** use `reliability.py` on an already owned newly provisioned
  disposable Unix-socket cluster and a new empty database. The
  [standalone variation guide](lesson25-variation.md#setup-ordinary-learner-account-linux)
  shows how to start and stop a new private cluster. For the ordinary reliability
  run, use its fresh-cluster setup with a different new empty database and the
  exports and command below **instead of** the variation-specific invocation.
- **Later combined testing:** `python3 -B scripts/postgres/lab.py` is currently
  the unified lessons32–37 workflow. It provisions a new owner-only no-TCP
  cluster and generated `_prior`, `_clean`, `_reliability` names, and includes
  persistence, reliability and security. It is not required for module 5 alone.
  See [testing setup](testing.md) and distinguish the ordinary wrapper from
  historical reference runs using a private launcher.

Before an authorized run, verify cluster and socket ownership, no other clients
or producers, enough local resources, and `listen_addresses` empty. Use user
`learner` and a new empty database. With no explicit database override the
standalone runner selects `inventory_reliability`; never use a saved fixture just
because its name matches. Set the exact new name and absolute socket **file**:

```sh
export INVENTORY_PG_VERIFY=private-socket
export INVENTORY_PG_SOCKET=/your/private/socket/.s.PGSQL.5432
export INVENTORY_TEST_RELIABILITY_DB=your_new_owned_empty_database
./mvnw -B -ntp -Ppostgres clean package -DskipTests
python3 -B scripts/postgres/reliability.py NEW_EVIDENCE_DIRECTORY
```

Build-with-tests-skipped is packaging, not verification. The driver checks
private transport, empty `listen_addresses` and an empty public schema; these
checks are not ownership proof. It starts and stops two app lifetimes and its
loopback HTTP stub. The cluster is caller-owned: stop only that cluster and
preserve its logs/data. Never use Python `-O`, shared or production data, or an
existing evidence directory. If prerequisites are unavailable, complete the
predictions using the retained reference matrix, not an invented learner result.

## Lesson 20 — distinguish the two database boundaries

`inventory.lock-mode=optimistic` (default): JPA reads stock/version, applies the
shared pure rule and flushes an UPDATE conditioned on `@Version`. A conflicting
writer cannot silently overwrite committed stock. The failed transaction is
rolled back before any bounded retry starts in a **new transaction**.

`--inventory.lock-mode=pessimistic`: the repository uses `PESSIMISTIC_WRITE` on
that SKU query. The read is serialized by PostgreSQL before deciding stock.
Neither mode is a Java `synchronized` substitute: these are database locks.
All writes, including audit and request-key linkage, commit atomically.

**Exercise:** predict two requests of four against stock five. The test holds a
real row lock in another PostgreSQL connection, sends two concurrent HTTP
requests, and observes both waiting via `pg_stat_activity`. Optimistic contenders
wait at UPDATE; pessimistic contenders wait at a locking SELECT (Hibernate emits
`FOR NO KEY UPDATE` on this PostgreSQL version). Release
only the test's lock. Expected: one 201, one 409 `INSUFFICIENT_STOCK`, stock1,
version1, one reservation/audit/request link. Optimistic mode logs one failed
transaction then a new attempt; pessimistic mode completes without that retry.
Inspect the real app logs rather than claiming conflict merely from HTTP status.

The lock wait is capped at 750ms, statements at 2000ms, and each transaction at
five seconds. The lock timeout can be configured in 100–3000ms; the contention
lab uses 3000ms to observe both waiters (the statement deadline still applies). A lock timeout returns 503 `LOCK_TIMEOUT` without automatic retry.
These are finite practice limits, not universal production tuning values.

## Lesson 21 — explicit durable request identity

The PostgreSQL API accepts optional `Idempotency-Key` on POST `/api/reservations`.
Keys are case-sensitive, 1–80 ASCII `[A-Za-z0-9._:-]` characters, with no expiry or deletion job. This earlier profile uses one
`local-learner` synthetic namespace. [Lessons 26–31](security.md) add authenticated
customer namespaces via V4. The memory adapter rejects
a supplied key with 400 instead of pretending to persist it. Omitting a key
keeps the earlier behavior: every valid POST can make another reservation.

V3 adds `reservation_request` without changing applied V1/V2. On the first
keyed request, INSERT ... ON CONFLICT plus SELECT ... FOR UPDATE serialize that
key. The row records exact parsed SKU and quantity and links to the committed
reservation in the same transaction as stock and audit. A rollback retains
neither a placeholder nor a false successful identity.

- Same key and same parsed payload: replay the original **201**, body and Location;
  no new stock write, audit, reservation or dependency call. The key can still
  be looked up and locked; “replay” does not mean zero database work. This persists across
  app restarts and does not require an in-process cache.
- Same key with another SKU or quantity: **409 `IDEMPOTENCY_CONFLICT`**. No mutation.
- Validation or dependency failure before commit: key is not consumed; a later
  explicit client request may try the same key. That is not a blind service retry.
- No key: a lost response is ambiguous; a new POST may duplicate. Never infer an
  exactly-once network protocol. Authentication-scoped namespaces are taught later;
  this unsecured profile and reservation GET are unsuitable for public customer data.

**Exercise:** race two identical keyed requests, compare body and Location, then
change SKU/quantity and verify 409. Query actual committed counts (all one),
restart the app and replay while the dependency is slow. Expect no dependency
call for an already committed key. The retained harness compares IDs and Location
between HTTP responses and counts linked rows in SQL; it does not print the stored
reservation ID from the key row. A direct ID comparison is an additional
read-only check, not existing evidence. Explain the concurrent key lock and rollback.

## Lesson 22 — retry only a known aborted transaction

`TransactionTemplate` completes a new `REQUIRES_NEW`, READ COMMITTED transaction
before returning, and rolls back before the loop can retry. There are at most
**three total attempts**, with 25ms then 50ms delays, only for optimistic-lock
failure or PostgreSQL `40001` (serialization) / `40P01` (deadlock). Exhaustion is
503 `RETRY_EXHAUSTED`; interruption is not ignored. Logs show mode and attempt,
not request keys, payloads, credentials or dependency contents.

No automatic retry for connection loss (`08xxx`), unique/integrity errors,
unknown SQL states, lock timeouts, dependency failures or arbitrary HTTP500.
An ambiguous commit needs reconciliation by an already supplied durable key;
this lesson does not implement automatic reconciliation of broken connections.
The dependency is read-only: do not insert irreversible external actions into a
transaction whose known-aborted attempt may be repeated.

**Exercise:** inspect the disposable `retry-faults.sql` trigger, which rejects a
real reservation insert **after** the stock flush. A nontransactional sequence
measures actual attempted inserts, without pretending those counters are business
state. One `40001` then success = two attempts, one committed reservation/audit;
always `40001` = three attempts, zero mutations and zero key rows; `P2025` = one
attempt, HTTP500, zero mutations. Replaying the successful key does not advance
the attempt counter. Remove the fault trigger in `finally`. Never add these
sequences/triggers to real migrations or a shared database.

## Lesson 23 — an actual bounded dependency

`--inventory.dependency-url=http://127.0.0.1:PORT/ready` enables an optional
read-only GET. Only that exact IPv4 loopback host, scheme/path and explicit port
are accepted; proxies and redirects are disabled. With no URL, the exercise is
explicitly disabled, not reported as a provider success. Request and outer
future deadlines are 200ms, including a deliberately slow **response body**.
An unfinished future is cancelled. Slow gives **504 `DEPENDENCY_TIMEOUT`**;
a completed non-200 or non-timeout I/O failure gives **503
`DEPENDENCY_UNAVAILABLE`**. HTTP timeout exceptions, including connect timeout,
map to the timeout branch. Neither dependency failure is retried by the
transaction retry policy.
No successful reservation or request identity may commit after either failure.

The test starts its own random-port HTTP server, delays the body, then returns
503, then returns 200. Expect unchanged stock and no key after each failure,
followed by one real commit when the local dependency recovers. Each failing
call results in exactly one downstream call. The server is stopped afterwards.
This read-only check inside a short transaction is a teaching tradeoff; it does
not provide downstream side-effect atomicity, circuit breaking or an outbox.

## Lessons 24–25 — acceptance and challenge

Record your commit, versions, both lock-mode SQL wait observations, all HTTP
exchanges, actual attempts, keys/conflict decisions, restart replay, before/after
stock/version/reservation/audit/key counts, and dependency deadlines/call counts.
The expected scarcity sum is four <= five, never negative. Retain failed logs
and use a new disposable database for a rerun. Reference solutions are the
PostgreSQL service/repository, V3, retry policy, local dependency and
`scripts/postgres/reliability.py`; tests do not replace learner observations.

For the guided comparison, identify the PESS row with the ready stub and two
independent four-unit keys; separate its wait/count evidence from the DEP and
retry fault cases. The four-unit harness asserts linked record counts and the
response contract; `4 <= 5` is the conservation calculation, not a recorded
standalone SQL `SUM`. For the changed-input challenge, use the separate
[lesson 25 variation](lesson25-variation.md): two three-unit intents, explicit
committed sum3, and replay/conflict on the known winner. Do not edit the fixed
four-unit driver or reuse its DB to get the changed-input result.

Challenge: explain why changing `@Version` without proving two contenders is
insufficient, why broad `catch-and-retry` duplicates side effects, why stale
request keys cannot simply be discarded, why key replay remains 201, and why
connection-loss ambiguity is not a proven rollback. Database restart/backup
restore, authenticated key ownership, production load/tuning and distributed
failure recovery are outside these verified boundaries.
