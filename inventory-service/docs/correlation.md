# Lesson39 — synchronous reservation correlation

The optional `correlation` runtime profile adds a generated UUID response
header `X-Request-Id` to the canonical synchronous `POST /api/reservations`.
It ignores inbound IDs. The single fixed-field completion event contains the
same server-generated ID, constant route label `reservation_create`, HTTP
status, `NONE`/`TIMEOUT`/`UNAVAILABLE` dependency symptom and elapsed ms.
The dependency symptom is captured where the existing reservation call fails;
its exception/status contract is unchanged. Request state is removed in
`finally`, including downstream exceptions. An escaping exception records a
fallback500 trace, not a guarantee of how every container error is mapped.

No raw path or query, inbound headers, body, business key, customer, credential
or exception text is captured by this trace. The elapsed measurement uses the
monotonic entry-to-completion interval, not exact downstream-only latency.
The existing dependency wait remains 200ms; that is not a request-wide upper
bound. No metric exporter, unique-ID metric label, async propagation, or
cross-process trace is added. Normal profiles are unchanged unless opted in.

## Build and one-case learner exercise

JDK21 and cached Maven inputs are required for an offline build:

```sh
./mvnw -o -B -ntp -Ppostgres,correlation-tests -Dtest=ReservationTraceTest clean package
```

The extra test source set is opt-in so the original Stage6 suite still expects
18 methods. Its focused test covers distinct IDs, fixed-field output, scope
cleanup after an escaping exception, excluded health route, and omitted
synthetic sensitive inputs. It does not start a server or contact a DB.

For the real check use the existing private cluster provisioning pattern in
[lesson25-variation.md](lesson25-variation.md), but do **not** invoke that
variation. As an ordinary learner create a new empty database owned by
`learner` called `course18_trace_<16 random hex>` on a new owner-only Unix-socket
cluster with TCP disabled. Verify ownership, no other client/producer,
>=1GiB memory and free disk and unused evidence directory. Keep the synthetic
JVM/stub on loopback; no old DB, global service, external address or live account.

Set `INVENTORY_PG_VERIFY=private-socket`, `INVENTORY_PG_SOCKET` to the absolute
socket **file** `.s.PGSQL.5432`, `INVENTORY_TEST_RELIABILITY_DB` to the new name,
and `INVENTORY_CORRELATION_NEW_OWNED_CLUSTER=confirmed` after those guards.
Run just:

```sh
python3 -B scripts/postgres/correlation_lab.py NEW_EVIDENCE_DIRECTORY
```

The driver uses profiles `postgres,secured,correlation`; synthetic login inputs
are generated in memory. It sends exactly one quantity1 reservation against
synthetic TRACE stock5 while the stub starts headers then delays its body.
Expect response504 `DEPENDENCY_TIMEOUT` and a generated ID matching exactly
one log event with `dependency=TIMEOUT`. Expect one downstream call, measured
client/server intervals each below2s for this controlled case, and state stock5
with zero reservations/audits/keys. Marker, fixture credentials, collected
cookies and tokens must not occur in the app log. This is scoped absence,
not a general audit of all logs or all types of encoding. Do not copy secret
values into worksheets.

Record expected versus actual in `correlation-results.json`, app/SQL logs and
scoped login status records. Use the same ID to identify the event, not the
business key or arrival timestamp. Driver stops app/stub; caller stops own
cluster and retains all results. Failure or timeout is not acceptance, and no
older suite replay is needed. This is the single-request measurement, not an
outage recovery, readiness slow-branch check, load test or hosted deployment.
