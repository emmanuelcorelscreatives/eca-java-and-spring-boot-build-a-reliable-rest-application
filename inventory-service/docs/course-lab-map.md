# Current course lab map: inputs, checkpoints and honest handover

Use one coherent inventory/reservation API, not a mixture of standalone original
snippets. The originals remain historical/reference materials. This map is an
additive current setup/solution index, **not** evidence of your own completion.
No hosted deployment, paid service, external identity or media is required here.

## Choose and record your stage

JDK21, Python3, pinned Maven wrapper3.9.16/Boot4.1.2. Begin at the service README;
record actual tool/revision/results in ENVIRONMENT.md. Default memory build and
opt-in PostgreSQL build produce the same target filename: never infer the profile
from its name or overwrite a retained artifact without preserving its digest.
Use clean when switching builds in your own separate checkout, not to relabel old
receipts. The retained reference9417a4b9… JAR is PostgreSQL-capable; runtime
`memory` is an explicit choice, not a persisted secured deployment. Future clean
builds can produce different bytes and require their own checks.

For PG exercises: ordinary learner, PostgreSQL16 tools, fresh owned socket-only
cluster, owner-only socket/evidence directories, no other client/producer,
>=1GiB available memory/disk, synthetic fixture only. Follow each companion's
name/opt-in/CPU requirements. No copying a partial lab into an old database.
Every run needs finite app/driver/tool/query cleanup and retained failures.
The ordinary learner launcher route and Windows commands are documented but not
independently verified across platforms. Dependency acquisition may require
network access by the learner; none is performed by static material checks.

| Lessons | Setup + exact input / exercise | Expected solution/evidence | Reference boundary |
|---|---|---|---|
| 2–4 | Original JShell records/collections/file exceptions. Predict valid/invalid construction and resource closure. | Work each original demonstration separately, record actual values/exceptions. | Originals preserved; standalone examples not independently replayed by owner. |
| 5–7 | Default memory build; InventoryExample and InventoryRuleChallenge. Stock8 reserve3 then4; reject shortage/unknown. | First remaining5, second1, unchanged source8; challenge7/0. Pure immutable decision and constructor injection solution in src/main. | Actual original baseline had10 JUnit; current default source has11 tests. Later counts belong to their own receipts. |
| 8–13 | Default memory app, random loopback port, PEN-01 initially10; POST qty3 then Location GET; malformed/invalid/missing/shortage exercise. | 201/canonical numeric id/sku/quantity, own resource200, stock7; expected400/404/409 without mutation. API contract, controllers/rules/tests are solution. | Actual memory HTTP/smoke; process restart resets state, not recovery or security. |
| 14–19 | postgres.md: fresh V1–V4, V1 prior fixture, bounded25-row inventory projection, commit qty3, JVM restart, own test trigger. | Bounded20 results; stock7/version1/reservation1/audit1 persists; forced insert rollback unchanged then fresh qty1 stock6/version2/two rows. | Real prior/fresh/restart/rollback receipts; not backup restore. |
| 20–25 | reliability.md: OPT/PESS contenders4/4 vs5, distinct/duplicate keys, explicit known-abort retry, slow-body loopback. | Unordered201/409, stock1, one linked commit; durable exact-key replay vs409 changed payload; only known-aborted retry, dependency504. | Real DB contention/HTTP/SQL, no generic unknown-commit retry. |
| 25 variation | lesson25-variation.md: separate3/3 vs5, new fixture; two held SELECT waiters. | 201/409, stock2/version1/one reservation/audit/key, qtysum3; exact replay and changed-payload409. | Separately observed3/3 PASS; old4/4 is different evidence. |
| 26–31 | security.md: synthetic Alice/Bob/operator, session+CSRF, scoped request keys, ownership and role exercise. | Login rotation/HttpOnly/SameSite, allowed owner vs denied other user/operator; unchanged rows on rejection; V4 customer key scope. | Local real secured fixture, legacy baseline retained; not public TLS/IdP/distributed sessions. |
| 32–37 | testing.md: category/fixture lifecycle matrix; unit vs real integration/HTTP/SQL/concurrency/security. Predict policy mutation failure and restoration. | Historical18 JUnit0 failures/errors/skips plus real suite; red5/1 then restored5/0, no weakened tests. | Actual prior artifact matrix; not current whole-tree reexecution. Denied-content representation extension remains unrun. |
| 38 | readiness.md: explicit readiness profile, real DB/ready→unavailable→ready stub. | MinimalUP/DOWN/UP readiness, livenessUP; business503 then201. Inspect ReservationReadiness and properties. | Earlier JAR readiness receipt, combined current O separately verified. Slow-readiness/real DB outage unrun. |
| 39 | correlation.md: explicit correlation, one legitimate slow-body intent, no sensitive logging. | 504/same generated response-log ID/TIMEOUT/elapsed, no mutations; fixed route/category labels, no ID metric label. | Actual one-call504/current artifact; not latency guarantee/universal logging audit. |
| 40–43 | Compare artifact digest/profile/schema; capops.md for combined operations exercise. Explain liveness vs readiness and recovery vs restart. | Actual O503 no mutation then fresh qty2/201/read200, SQL3:1:1:2:1:1, two IDs/events; canonical contract retained. | O one exact local fixture, not latest R admission or real backup recovery. |
| 44–47 | load45.md: four waves GET+two independently keyed qty1 POST, stock8, concurrency3; then shortage only at zero. Write acceptance/runbook from receipts. | Exact12 =>4GET200+8POST201, SQL0:8:8:8:8:8:8; separate409 unchanged. Reconcile known failures/commits, no hidden retry. | First failed wave retained; second envelope passed. No production scale/percentile/RTO guarantee. |
| 48–49 O | capops.md exact four profiles, new private DB, no warm writes. Predict failed qty1 no mutation then new qty2 success. | Minimal health, request/log IDs, ownership/audit/key SQL, process stop proof. | Observed owner O PASS, separate parent readback, not independent capstone. |
| 41/46/48–49 R | restore.md: new source+target; B0 qty2, dump, known post-backup B1 qty1, target B0, new target qty1. | Expected exact data/history/checksum/sequence/catalog comparison and joined IDs/keys, cutoff reconciliation, safe lifecycle. | **INCOMPLETE** reference: first readinessDOWN, no business writes/archive/restore. Current assertion repair STATIC ONLY. |

## Work a complete exercise, including negative outcomes

For any row, write your prediction before execution: stage/artifact/profile,
fixture, allowed response and independent stock/version/row vector. Capture
observed responses/SQL/elapsed/cleanup separately. A green HTTP response is not
SQL conservation; a parsed script is not a migrated database. A timeout or an
unresolved sent write is not a known rollback. Stop; do not replay to force a
count. Reference solution is the linked source/docs/test path, not a canned PASS.
For security work, use legitimate role/ownership controls only; do not construct
exploit paths. Never copy cookies, keys or credentials into logs/submissions.

R and the later admission diagnostic both recorded readinessDOWN. The second
used anonymous health and a successful ready-stub baseline, yet still failed;
no established root cause. Current material repairs assertion/receipt correctness
only. Do not change200ms policy, security, readiness detail, optional dependency
or frozen historical source to manufacture success. No new R/diagnostic run is
implied by this map. An authorized run would need fresh resources and its own
new evidence; existing data must not be reset or reused.

## Submission and independent handover

Include revision/artifact digest/profile, exact input intent, expected vs actual
HTTP/SQL/events, failed/incomplete receipts and owned cleanup. Keep dependencies,
helper imports and migrations together. The archive itself (synthetic keys/data)
belongs in private lab storage, never Git or public delivery. An independent
reviewer must establish clean checkout/prerequisites/artifact and perform one
coherent authorized acceptance plan; unrelated earlier fixtures cannot be added
together as proof of that combined run. Restore/RTO, older artifact compatibility,
Windows, hosted/cloud and full public deployment remain unverified. See
[coverage.md](coverage.md) and [download-map.json](download-map.json).
