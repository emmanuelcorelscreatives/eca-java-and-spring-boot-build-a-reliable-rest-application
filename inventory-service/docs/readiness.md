# Lesson38 additive repair — opt-in, local readiness

This companion implements an opt-in, dependency-aware readiness signal
for the isolated local learner environment. It is not a hosted deployment guide.
Use JDK21 and the `postgres` Maven profile; the default memory build and the
original Stage6 eighteen-method suite stay unchanged. Extra unit checks live
in the separate `readiness-tests` build profile:

```sh
./mvnw -o -B -ntp -Ppostgres,readiness-tests -Dtest=ReservationReadinessTest clean package
```

Offline assumes dependencies are already in your local Maven cache. Without
that prerequisite stop and report setup unavailable, not PASS. The unit test
uses doubles only for JDBC failure/control; real local runtime verification
is provided by the separate driver below, not by those mocked outcomes.

## Policy and paths

Combine runtime profiles `postgres,secured,readiness` in your owned local app.
Keep the existing three distinct synthetic `LAB_*_PASSWORD` inputs private as
in [security.md](security.md). Use the explicit private Unix socket, database
and learner user settings in [postgres.md](postgres.md). Do not use shared DB,
public HTTP or a global service. Keep the existing loopback bind and details/
components hidden. The readiness signal is a read-only `SELECT 1` followed by
the existing optional local availability check. Its explicit enabled URL must
be `http://127.0.0.1:PORT/ready`; no public host, redirect, query or credential
is accepted. Blank dependency URL means disabled, NOT remotely verified.

| Anonymous path with opt-in secured profile | Healthy expected | Required local dependency unavailable expected |
|---|---|---|
| `/actuator/health/liveness` |200 / UP|200 / UP|
| `/actuator/health/readiness` |200 / UP|503 / DOWN|
| `/actuator/health` |200 / UP|503 / DOWN (aggregate)|

Readiness includes application readiness state and `reservationReadiness`.
Liveness includes only application liveness state, not the database or stub.
Only these exact additional health paths are permitted when the runtime
`readiness` profile is enabled; no wildcard exposes component paths. Before
this opt-in, original secured health permissions are retained. The response
contains status and possibly safe group names, never internal components,
causes, addresses or credentials, even when authenticated. `/actuator/env`
and individual indicator paths remain forbidden to a customer.

Database connection acquisition keeps the existing finite pool bound5s,
JDBC socket bound10s; the probe statement requests1s. These are layered bounds,
not a claimed200ms total-health deadline. The downstream reuses the existing
200ms client check with no automatic retry. Health invokes it independently
of reservation submissions and never mutates stock or claims a key. Health
may consume a pool slot; do not treat it as a load test or query it in a loop.
No database outage or global failure is needed for the local comparison.

## Bounded learner runtime exercise

Use a new private ordinary-user cluster with TCP disabled and a short owner-only
socket directory as shown in [lesson25-variation.md](lesson25-variation.md).
That file's cluster provisioning pattern can be used without its variation
invocation. Create a NEW empty database owned by learner named
`course18_ready_<16 random hex>` (generate with Python secrets), never reuse a
saved DB. Confirm ownership, no other producer/client, >=1GiB memory/free disk
and a new evidence path. Set only:

- `INVENTORY_PG_VERIFY=private-socket`
- `INVENTORY_PG_SOCKET` = your absolute socket **file** `.s.PGSQL.5432`
- `INVENTORY_TEST_RELIABILITY_DB` = that new generated readiness database
- `INVENTORY_READINESS_NEW_OWNED_CLUSTER=confirmed` after those guards

Then run just `python3 -B scripts/postgres/readiness_lab.py NEW_EVIDENCE_DIRECTORY`.
Do not invoke lab.py/test_suite.py/reliability.py to run this check. The driver
uses only fixture transport, local ready stub, session helper and cleanup; it
creates no cluster/database and stops only its app and stub. The caller must
stop its own cluster in finally and retain data/logs, including failures.

Predict minimal readiness UP, stub unavailable -> DOWN while liveness stays
UP, then stub ready -> UP. The driver checks real PostgreSQL, actual anonymous
status/body/privacy, a legitimate customer's dependency503/no mutation and
healthy201/body/Location/read, and protected internal paths. It writes
`readiness-results.json`, app/session/SQL logs only after appropriate assertions.
It checks generated fixture secret/session/token literals are absent from its
app log. This is scoped redaction, not a universal logging audit.

Exercise: explain why shortage409 does not imply unready, why a disabled optional
stub is not a checked dependency, and which state must stay unchanged during a
health query. Worked answer: business rejection differs from availability;
blank URL performs no downstream call; health has no reservation writes or key
claims. Preserve observed columns separately from predictions. No timeout/
slow-body branch, DB outage, public TLS, orchestration, metrics, packaging
release or production readiness is established by this bounded comparison.
