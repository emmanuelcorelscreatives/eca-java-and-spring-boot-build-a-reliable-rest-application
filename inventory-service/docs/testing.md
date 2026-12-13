# Lessons 32–37 — one failure-focused testing strategy

The taught test categories now run as one finite suite on unique, owned,
disposable PostgreSQL databases. Reuse the verified source, not previous PASS
labels: each suite invocation records actual commands/results in a new receipt.
No saved/shared database is cleared, migrated or substituted into this run.

## Setup and one-run entry point

Use JDK21 (`JAVA_HOME`), Python3, locally available PostgreSQL16+ server/client
tools and Maven Central dependency access on an isolated Linux practice machine.
No live identities, paid services, Docker daemon or public ports are needed.
Use a short local checkout path as an ordinary learner account:

```sh
cd inventory-service
python3 -B scripts/postgres/lab.py
```

The wrapper creates a new private owner-only Unix-socket cluster with TCP
disabled, invokes the unified suite, stops its own cluster in `finally`, and
retains data/logs. No install, global service or port configuration is changed.
The course's prior sessions and source receipts remain separate.

If the cluster is already caller-managed, first verify ownership, no live app,
no other client sessions, absent worker/permit conflict and enough resources.
Use **only a newly authorized disposable private cluster** with a new socket:

```sh
export INVENTORY_PG_VERIFY=private-socket
export INVENTORY_PG_SOCKET=/your/private/socket/.s.PGSQL.5432
python3 -B scripts/postgres/test_suite.py NEW_PRIVATE_EVIDENCE_DIRECTORY
```

Do not use Python `-O`. The suite validates a real socket, empty
`listen_addresses`, Unix transport, user `learner`, zero other client backends,
>=1GiB available memory (on Linux) and >=1GiB free disk. The caller must prove
cluster ownership: SQL username alone is not sufficient. It generates an
unpredictable `course18_<16hex>` prefix and creates exactly three new databases:
`_prior`, `_clean`, `_reliability`. It checks names do not already exist and
never drops, resets or cancels existing work. An existing evidence directory is
an error, not an invitation to erase the last attempt. Record socket/ownership
and no-live guards before starting. Stop the caller-managed cluster afterwards.

No automatic resume/replay: `suite.json` records created DBs and each completed
stage. On failure retain all evidence, reconcile which stage actually ran, and
resume only unfinished work after fresh guards; do not blindly replay successful
operations. A clean independent rerun, if needed, uses new generated DBs.

## Evidence and expected matrix

| Lesson/category | Actual boundary | Required expected result / receipt |
|---|---|---|
|32 unit|Pure rule arithmetic, immutable source, invalid input; policy/identity unit cases|JUnit XML:6 rule +2 map service +1 retry policy +5 identity policy checks, all green|
|33 integration|Real Flyway V1→V2→V3→V4, rows and legacy-key migration; actual PostgreSQL transaction|Upgrade test1 green; prior stock8/version1/reservation2 preserved, legacy key owner local-learner, history1,2,3,4, rerun0; no in-memory DB substitute|
|34 HTTP contract|Real loopback HTTP conversion/status/body/Location; session/role/owner behavior|Default HTTP3 green; packaged persistence/reliability/security JSON/status/SQL receipts; own reads200, cross-owner404, roles403, unauthenticated401, POST201|
|35 concurrency|Held real row lock plus two HTTP contenders and observed PG lock waiters|Optimistic UPDATE versus pessimistic locking SELECT, one201/one409, stock1/version1/reservation1/audit1/key1|
|36 combined suite|All above plus rollback/restart/key/retry/dependency failures|18 JUnit tests,0 failures/errors/skips, then all three actual packaged suites exit0; final suite.json PASS|
|37 negative control|Private source COPY, isolated owner-policy unit test only|Deny valid customer too broadly → exactly1 failure of5; restored copy →5 green; no weakened app, server, DB or exploit execution|

The counts are assertions about the current source, not a claim that another
machine has executed them. The JUnit total18 includes the three HTTP tests,
five identity policy tests and one migration test exactly once. Test fixture
identity objects in a unit test do not prove session authentication; the real
session script supplies that missing evidence. Likewise a lock annotation does
not prove contention: inspect `pg_stat_activity` and the actual app outcomes.

## Fixture lifecycle and receipt layout

1. Reserve a new evidence directory atomically; record run ID and3 owned DB names
   in `suite.json`. Admission failure does not cancel another client or delete data.
2. Maven `-Ppostgres clean verify` targets only the unique `_prior` database for
   migration tests. The default memory HTTP tests stay in memory mode. Preserve
   exact Surefire XML under `junit-postgres/`, reject any skipped migration test.
3. Package checksum is recorded before other build variants can replace target.
4. `_clean`: `persistence/` holds fresh migration, explicit25-row fixture, bounded
   projection, 201/Location/read, restart, real insert failure/rollback and recovery.
5. `_reliability`: `reliability/` holds real lock contention/duplicate identities,
   SQL40001 once/twice, exhausted3, nontransient1, slow-body timeout/downstream503.
   Test fault triggers/sequences are removed in `finally`; no business successes
   are regenerated or relabeled as recovery of an ambiguous original call.
6. The same run-owned `_reliability` then receives `security/`: synthetic
   environment-only passwords, csrf/session/role/ownership checks, preservation
   of all legacy rows and keys. Cookie/token/password values stay out of evidence.
7. Offline unit negative control uses a COPY under the evidence directory. It
   broadens denial, not permission: valid owner read wrongly fails. No app server
   starts and no DB is contacted by that focused unit check. Capture red XML
   separately before restoration; keep green XML separately too. Source repo and
   tested jar never contain the seeded defect.
8. On success, retain per-step exits/time, XML, actual SQL/HTTP logs, negative and
   restored-control receipts. The suite never drops DBs; the caller/wrapper shuts
   down the private server, not a system service. Build/temp work is process-bound.

Each child command has a finite timeout; its own process group is stopped on
interruption. Applications terminate in `finally`, downstream server stops,
libpq statements are bounded and each live HTTP call has its own deadline.
The full entry point can take several minutes on a busy/cold-cache machine.
A timeout/remaining created database is not proof of acceptance or a reason to
reset a saved cluster. Inspect `suite.json` and retain failed logs first.

## Learner exercises and worked solution map

- **32:** predict 8−3=5/source8, exact stock→0 and shortage rejection. Implement
  assertions before editing the pure rule. Compare `InventoryRulesTest`.
- **33:** explain why transaction-flush is not commit and why a test-wrapped
  rollback can hide a missing service boundary. Compare the migration test and
  real BEFORE INSERT fault / independent committed SQL reads in `verify.py`.
- **34:** fill expected status/body/Location/identity before sending requests.
  Compare `HttpContractTest` and `security_lab.py`; do not infer authorization
  from a status-only unit test or record tokens/passwords in a worksheet.
- **35:** coordinate both contenders with the held DB lock, not arbitrary sleep
  alone. Identify UPDATE versus locking SELECT in recorded SQL waits, then check
  conservation of stock and exactly one audit per success. See `reliability.py`.
- **36:** run the suite on your newly reserved private fixture and assemble an
  evidence index: category, revision, input, expected, observed, receipt, limits.
- **37:** predict which valid-owner test fails if the policy denies every
  nonoperator. The supplied offline mutation should fail
  `authenticatedOwnerMayReadOwnReservation`; restoration should pass all5.
  This defensive, overrestrictive regression demonstrates sensitivity without
  reproducing an authorization weakness or exposing an unsafe runtime.

The completed source/tests/scripts are the worked solution. Do not rewrite a
PASS receipt or weaken assertions to obtain green. No live identity testing,
vulnerability reproduction, exploit development or public security claim.

## Honest boundaries

JUnit XML parsing and actual real-service scripts cover this local taught
matrix, not production readiness. No public TLS/IdP/MFA, distributed sessions,
full workload benchmark, arbitrary network-loss recovery, backup restore,
Windows/macOS socket-runtime compatibility or complete secret-log audit is
proven. Ordinary-user wrapper and exact root/private launcher execution must be
reported separately. Later operations/metrics/recovery and capstone remain open.
