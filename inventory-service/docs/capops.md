# Lessons48–49 additive operations gate O — one artifact, failure and recovery

This focused learner helper implements only combined local operations O. It is
not an independent clean-room capstone, database restore R, production readiness,
real DB outage, software rollback, or a repetition of the earlier suites.
Application source, migrations, four profiles and the 200ms dependency policy are
unchanged. Recover the existing PostgreSQL-capable JAR first: SHA256
`9417a4b90f9efbeace01e96ba13e3e15c5b817f5cb10354901dac595656ceb58`
(application baseline484d2b8). Do not silently build or substitute another JAR.

## Setup and single entrypoint

Use ordinary isolated Linux learner identity, Python3, JDK21, PostgreSQL16 tools,
>=1GiB available memory and free disk. Follow the **provisioning only** procedure
in [lesson25-variation.md](lesson25-variation.md), without invoking its test.
Create a NEW owned no-TCP cluster/socket, owner-only socket directory and one
empty database owned by `learner`, named `course18_capops_<16 random hex>`.
Never reuse/reset an earlier or shared database. Confirm no other client or
producer, current artifact/source identity and resources before proceeding.
The helper repeats socket/ownership/no-other-client/empty-schema checks.
It starts only its own app and stub on ephemeral loopback ports.

From inventory-service/, set JAVA_HOME to JDK21 and these variables privately:

```sh
export INVENTORY_PG_VERIFY=private-socket
export INVENTORY_PG_SOCKET=/your/NEW/private/socket/.s.PGSQL.5432
export INVENTORY_TEST_RELIABILITY_DB=course18_capops_YOUR16HEX
export INVENTORY_CAPOPS_NEW_OWNED_CLUSTER=confirmed
export JAVA_TOOL_OPTIONS='-Xms32m -Xmx256m -XX:ActiveProcessorCount=4'
taskset -c 20-23 python3 -B scripts/postgres/capops_lab.py NEW_EVIDENCE_DIRECTORY
```

Replace placeholders; do not copy them literally. Check CPUs20–23 are allowed
for your process; otherwise STOP, do not change host affinity or the envelope.
Clear unrelated Spring/server/management/Java overrides in the isolated launcher.
The reference launcher also bounds the whole driver180s; request socket timeouts
are2s for direct stub and8s for app; SQL10s, app startup100s, own app termination
12s then kill/wait5s, stub join3s. Socket bounds are not a hard total-request
service SLA. Caller must bound the process group and stop ONLY its new cluster
in finally (reference PG terminate20s then kill/wait5s). Do not invoke Maven,
old suites or external dependencies. Keep every failed evidence directory.

## Predict, exercise, and worked solution

Runtime is exactly `postgres,secured,readiness,correlation`, pessimistic stock
mode. Before seeding or business writes: measure a direct ready-stub200, then
minimal liveness200UP and readiness200UP. Migration history must be1,2,3,4.
Seed CAP-OPS stock5/version0, generate synthetic session passwords in memory and
log in Alice using the existing defensive CSRF/session fixture. No warm writes.

1. Set ONLY the owned loopback stub to completed-unavailable. Readiness must be
   503 with exactly `{"status":"DOWN"}`; liveness200 with only UP. Send exactly
   ONE valid qty1 keyed intent. Expect503 `DEPENDENCY_UNAVAILABLE`, no Location,
   a generated UUID X-Request-Id and exactly one same-ID fixed-route completion
   event with status503, symptomUNAVAILABLE and measured monotonic elapsed_ms.
   Independent SQL must remain `5:0:0:0:0:0` (stock/version/reservations/quantity
   sum/audits/scoped keys). A completed503 is not permission for blind replay.
2. Restore ONLY the stub to ready. Readiness200UP and liveness200UP must recur.
   Send ONE **new** qty2 intent under a different key, not a retry of the first.
   Expect201 body `{id:<positive integer>,sku:"CAP-OPS",quantity:2}`, Location
   `/api/reservations/<id>`, and own GET200 with equal body. Its generated ID
   must differ from the failed request and match one event status201/NONE.
3. Independent SQL must now be `3:1:1:2:1:1`; verify the exact returned reservation
   ID, Alice ownership, item/quantity, CREATED audit and scoped key linkage. The
   helper compares the random key by digest so the key is not written in sql.log.
   Failed intent must have left no reservation, audit, key or stock version.

Expected downstream counts are **separate categories**: direct stub1,
readiness3, liveness0, business2, own read0 =6 total. Health probes are not
business calls. No hidden retries; any ambiguity or unexpected result stops
new writes and saves a best-effort independent SQL readback. Never weaken the
200ms policy or suppress a failed call to obtain PASS.

Inspect `http-observations.jsonl`, `session-checks.jsonl` (status only), `sql.log`,
`capops.log`, `capops-results.json` and the caller's lifecycle receipts. The two
business trace rows must be the only completion rows. Compare client elapsed and
server elapsed as distinct measurements, not a scale/latency guarantee. Generated
passwords, session/CSRF values, keys and a synthetic header marker must be absent
in the app log; this is a finite marker check, not a universal log audit. Health
responses must contain no component, detail, path or exception representation.
Keep a failed or partial run INCOMPLETE; an unresolved started write is ambiguous
and must never be automatically replayed. App/stub/cluster cleanup is required
before handing evidence to a reviewer; source assertions alone are not runtime
acceptance. Actual reference results are recorded separately after execution.

## Submission and remaining gates

Submit exact revision/JAR/helper/source hashes, effective profiles and execution
envelope, raw responses, events, SQL before/after and owned-process/socket stop
proof. Explain why recovered dependency availability is neither logical restore
nor independent installation. R remains separately proposed, with no automatic
execution. Earlier drafts and failed L45 attempts remain historical evidence.

## Actual reference O observation (not independent capstone acceptance)

One fresh Unix-only PostgreSQL16 run of this helper and the exact9417… JAR
completed PASS under the stated CPU20–23/JVM4 envelope. All four profiles were
active together; unchanged200ms dependency bounds. Direct ready-stub baseline
was200 in0.003628s; six minimal health responses were livenessUP/readinessUP,
readinessDOWN/livenessUP, readinessUP/livenessUP. No warm reservation writes.

Planned unavailable qty1:503/DEPENDENCY_UNAVAILABLE, client1.042295s, same-event
server1032ms; stock/version and all row counts unchanged5:0:0:0:0:0. Fresh qty2:
201, client1.405916s/server1393ms, distinct same-event generated ID; own GET200,
SQL3:1:1:2:1:1 and exact owner/audit/key link verified. These whole-business
measurements are not the dependency's200ms timeout and are not a latency SLA.
Direct baseline1 + readiness3 + business2 =6 downstream calls, no hidden retries.
App exited143 by owned termination, stub stopped and PostgreSQL exited0 with
shutdown confirmation. All generated sensitive literals were absent in this app
log. No old suite/build replay or R restore was run. Keep direct runtime and
lifecycle evidence separate from any parent or independent acceptance decision.
