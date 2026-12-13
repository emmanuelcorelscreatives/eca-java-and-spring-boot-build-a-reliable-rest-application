# Lesson45 — one measured, bounded mixed workload

This additive companion implements the earlier workload exercise. It does not
edit the original reliability/variation/trace drivers or frozen course drafts.
Use the existing exact PostgreSQL-capable JAR first; no whole-suite replay or
rebuild is needed merely to identify the retained artifact. The verified source
baseline is484d2b8 and the retained JAR SHA-256 is
`9417a4b90f9efbeace01e96ba13e3e15c5b817f5cb10354901dac595656ceb58`.
New harness/docs are outside that JAR; application behavior remains unchanged.

## Prerequisites and safe entrypoint

Ordinary isolated Linux learner account, Python3, JDK21, PostgreSQL16+ tools,
>=1GiB available memory and disk, fresh owned cluster/socket and no other client
or producer. The app and ready stub bind loopback only. Use the private cluster
provisioning pattern in [lesson25-variation.md](lesson25-variation.md) but do NOT
invoke its driver or reset its saved database. Create a NEW database owned by
learner named `course18_load_<16 random hex>` and a NEW evidence directory. Use
private owner-only socket storage with `listen_addresses=''` (no TCP).

Set `INVENTORY_PG_VERIFY=private-socket`, `INVENTORY_PG_SOCKET` to the absolute
socket FILE `.s.PGSQL.5432`, `INVENTORY_TEST_RELIABILITY_DB` to the new name, and
`INVENTORY_LOAD45_NEW_OWNED_CLUSTER=confirmed` only after ownership/no-live guards.
Keep unrelated app/Java/database environment overrides out of the learner shell.
Restrict the test process and its future children to CPUs20–23 for the separately authorized second execution envelope:

```sh
# From inventory-service/, using an available allowed CPU pair for this account:
taskset -c 20-23 python3 -B scripts/postgres/load45_lab.py NEW_EVIDENCE_DIRECTORY
```

No host CPU setting is changed. First verify20–23 belong to `os.sched_getaffinity(0)`; stop otherwise. App JVM heap/thread bounds can be supplied by the owned
launcher (`-Xms32m -Xmx256m -XX:ActiveProcessorCount=4` for the reference).
No Maven, prior suite, global service, live identity or external dependency call
belongs in this exercise. The caller stops only its new cluster in finally;
the driver stops only its own app and stub and retains all output.

## Exact measured schedule and assertions

Runtime `postgres,secured,correlation`, pessimistic stock mode, ready loopback
stub, private real DB. Generate synthetic passwords in memory; establish one
ordinary Alice session before measurement. Workers use copies of that session's
cookie header privately, not a shared mutable client jar. No secret values are
recorded. Seed LOAD-45 with stock8/version0 and confirm the baseline.

Each of exactly four waves has three client tasks: one item GET and two POSTs
with quantity1 and distinct valid keys. A four-party barrier (three workers plus
coordinator) releases each wave. Await all results before the next wave. Measure
from first release through all wave completions; startup, login, seeding, warm
item read, final read/SQL and ninth shortage are outside the interval.

Expected measured count:12 submitted and completed, four200 reads and eight201
writes, eight distinct reservation IDs, correct body and Location. Intermediate
read stock is order-dependent in0..8; final read must be0. Independent SQL checks:
stock0/version8, eight reservation rows and total quantity8, eight audits, eight
scoped linked keys and eight fully consistent reservation/audit/key relationships.
Exact committed IDs and key set must match successful slots, not merely counts.
The ready stub receives eight measured calls, not hidden client retries.
The second envelope includes one independent timed ready-stub baseline and
read-only app-health availability probes before seeding. Existing profiles are
unchanged: liveness/readiness group paths may be denied because no readiness
profile was enabled; aggregate health must be200/UP. No warm-up writes run.

After actual eight successes and stock zero are established, send exactly one extra qty1 reservation under a NEW key.
Expect409 `INSUFFICIENT_STOCK`, no Location, and identical committed state; the
ninth dependency check raises total stub calls to9. The current trace app log
must have exactly nine completion events and zero transaction-retry events.
No deliberate timeout, overload, malformed input or outage is generated.

Per-client socket timeout is at most8s and clipped by remaining measured time;
barrier waits2s and measured deadline30s. These are client/acceptance bounds, not
a promise of server-wide latency. Exceeding the window fails acceptance, stops
new waves and retains submitted/completed/error/unresolved slot data. It never
retries a write to fill a missing result. Best-effort independent SQL records
partial state. App startup and owned cleanup have existing finite bounds; the
owner launcher also gives the entire driver180s. Keep a failed attempt intact.

## Exercise, worked expectations and interpretation

Predict the twelve statuses, expected0:8:8:8:8:8:8 vector (stock/version/count/
quantity/audits/keys/fully-linked), then compare the separate ninth409. Fill actual
measured seconds and completed-per-second only from the run. Report observation
errors or unexpected statuses, not only successful counts. `load45-results.json`
is the summary; `http-observations.jsonl` preserves all slots/outcomes/timing and
SQL/app/session logs support assertions. No key/cookie/token/credential values
are printed in HTTP observations. Known generated sensitive literals are checked
absent in that app log; this is not a universal logging/history audit.

Do not compare this short local twelve-operation measurement with production
capacity. No offered-rate sweep, long warm-up, percentile guarantee, many users,
distributed network, sustained throughput or exhaustion test was performed.
Two clients released together are not proof of the specific held-row overlap;
the earlier independent contender fixtures provide that separate evidence.
Retain actual local tool/artifact/configuration and CPU conditions with the result.

## Reference execution status (first attempt, not acceptance)

The first bounded local execution stopped after wave1: one read200 and two
write504 `DEPENDENCY_TIMEOUT`. The stub was configured ready, but the existing
200ms dependency policy still expired; a unique scheduling/cold-path cause was
not established. The three responses completed in about1.259s for that partial
wave. Independent committed state remained8:0:0:0:0:0:0. Later waves and the
ninth shortage were NOT RUN. No throughput or full-load acceptance follows.
The source expects strict4x200+8x201; it was not weakened. App/stub/cluster
stopped and all failure receipts were retained. Do not replay automatically,
raise the dependency timeout, disable it or substitute another workload to
turn this first result green. A separate reviewed decision is needed for any
new attempt, with its own new fixture and evidence.

## Distinct second-run collection policy

The first run remains intact and failed. The authorized second run changes only
the execution envelope to CPU20–23/JVM4 and outcome collection, not JAR/profiles/
stub-ready/dependency200ms/status targets or conservation. Known HTTP rejections
are recorded and all four waves continue. Ambiguous/unclassified outcomes or a
measurement-bound failure stop new waves; no write is repeated. All submitted
workers are collected before a later wave. Strict4x200+8x201 is still required
for workload PASS. COMPLETE_WITH_HTTP_FAILURES is not PASS. Derive conservation
from N actual confirmed successful commits: stock8−N, version/reservation/sum/
audit/key/fully-linked each N. Match actual committed IDs/keys; any mismatch
fails. The ninth is skipped unless N=8 and independently verified stock0.
No rate extrapolation or hidden retry; partial/failed counts remain reportable.

Observed in the separately authorized second envelope: all12 completed in
1.902996s (4×200, 8×201, zero unexpected/ambiguous), SQL0:8:8:8:8:8:8, separate
ninth409 unchanged. Independent stub baseline200 at0.006572s, aggregate
health200/UP; group paths401 under unchanged profiles, not readiness evidence.
One baseline + eight measured + one shortage stub call, no retry events.
First failed result retained; this comparison does not isolate a causal change
or support a throughput/capacity extrapolation. No further replay is implied.
