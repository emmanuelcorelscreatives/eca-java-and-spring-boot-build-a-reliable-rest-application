# Lessons48–49 gate R: private logical restore and backup cutoff

This additive lab is a **same-current-artifact logical restore rehearsal**, not
independent capstone acceptance, production recovery, database downgrade or
older-binary compatibility. It never contacts an existing/shared database.
Recover the PostgreSQL-capable JAR with SHA256
`9417a4b90f9efbeace01e96ba13e3e15c5b817f5cb10354901dac595656ceb58`
first (application baseline484d2b8). No Maven/build, O replay or earlier suites.
Runtime uses postgres,secured,readiness,correlation together, pessimistic stock
mode, ready loopback fixture and unchanged200ms dependency policy.

## Current revision: assertion/receipt repair, STATIC ONLY

The failed2467d56 source and original failure receipts are preserved in Git and
private history. The current successor does not alter application source, JAR,
health details, security or200ms bounds. No new run has been authorized/performed.
The later anonymous diagnostic also returned503DOWN after a successful direct
stub baseline; root cause remains unknown. Do not rerun this guide to investigate
or bypass admission. The shell below is a future learner route, not an instruction
to resume the stopped owner job or a successful restore receipt.

Current changes: per-response-ID/qty/owner/key-digest SQL links, retained immutable
B0 reservation/audit/key rows after B1 and target writes, aggregate ORDER BY,
constraints/indexes/sequence-settings catalog subset, explicit TOC entry sets and
Flyway validate/no-migration receipts. Tool outcomes are durably STARTED before
execution and distinguish nonzero/timeout/OS failures. Phase and independently
checked source/target readbacks survive failure. Safe echo sentinel preserves
status without secret content; scoped log marker checks also run after failures.
Child app/libpq environment is allowlisted; private evidence parent required.
Each future app has one direct stub baseline and anonymous health admission
**before** login, including B1; no repeated health-until-green. A negative probe
stops all subsequent writes. These changes are unexecuted DB/HTTP/tool code.

## Preconditions and reproducible safe setup

Use an ordinary isolated Linux learner account, JDK21 JAVA_HOME, Python3,
PostgreSQL16 matching server/client tools (including pg_dump/pg_restore), >=1GiB
available memory/disk, and allowed CPUs20–23. Stop if any prerequisite is absent.
No install, host/service changes, live identities, network database or production
traffic. Verify source/JAR identity and no other producer before creating a fresh
cluster. Clear unrelated PG/Spring/server/management/Java/inventory overrides.
Never set the explicit opt-in against an old or shared cluster.

Run only from inventory-service/, with the recovered exact JAR already in target.
Use a short local path without quote/newline for PostgreSQL socket limits. This
example retains the whole new private directory, including data on failure:

```bash
(
  set -euo pipefail
  umask 077
  test "$(id -u)" != 0
  # Verify CPUs20–23 are allowed before taskset; do not change host affinity.
  python3 -c 'import os; assert {20,21,22,23} <= os.sched_getaffinity(0)'
  # Applies to this subshell and all future owned children, including PostgreSQL.
  taskset -pc 20-23 "$BASHPID" >/dev/null
  work=$(mktemp -d "${TMPDIR:-/tmp}/restore18.XXXXXXXX")
  mkdir -m 700 "$work/socket"
  printf 'Retain this private directory: %s\n' "$work"
  timeout 60 initdb -D "$work/db" -U learner --auth-local=trust --auth-host=reject \
    --encoding=UTF8 --no-locale >"$work/initdb.log" 2>&1
  trap 'pg_ctl -D "$work/db" -m fast -w -t 25 stop >>"$work/cluster-stop.log" 2>&1' EXIT
  pg_ctl -D "$work/db" -l "$work/postgres.log" -w -t 30 \
    -o "-c listen_addresses= -c unix_socket_directories='$work/socket' -c max_connections=12 -c shared_buffers=16MB" start
  src=$(python3 -c 'import secrets; print("course18_capsrc_"+secrets.token_hex(8))')
  dst=$(python3 -c 'import secrets; print("course18_caprestore_"+secrets.token_hex(8))')
  timeout 15 createdb -w -h "$work/socket" -p 5432 -U learner "$src"
  timeout 15 createdb -w -h "$work/socket" -p 5432 -U learner "$dst"
  export INVENTORY_PG_VERIFY=private-socket
  export INVENTORY_PG_SOCKET="$work/socket/.s.PGSQL.5432"
  export INVENTORY_TEST_RELIABILITY_DB="$src"
  export INVENTORY_RESTORE_TARGET_DB="$dst"
  export INVENTORY_RESTORE_NEW_OWNED_CLUSTER=confirmed
  export JAVA_TOOL_OPTIONS='-Xms32m -Xmx256m -XX:ActiveProcessorCount=4'
  taskset -c 20-23 timeout --signal=TERM --kill-after=20s 600s \
    python3 -B scripts/postgres/restore_lab.py "$work/evidence" \
    >"$work/restore-driver.log" 2>&1
)
```

The socket environment value is the socket **file**, not directory. Local trust
is restricted by the fresh owner-only directory; host authentication is reject,
listen_addresses empty. The helper rejects root/optimized Python, incorrect JAR,
wrong names/socket ownership/affinity/JVM envelope, nonempty source or target,
unexpected DB user/owner, other clients, non-Unix transport or max_connections
other than12. Query bounds are statement5s/lock3s and subprocess10s. Guards run
again while apps are quiescent, including target emptiness immediately before
restore. Never reuse this directory or database pair after a partial run.

App startup100s, request socket8s, each dump/list/restore60s; app terminate12s then
kill/wait5s, stub join3s. The caller bounds the complete run and stops only its
new cluster; the reference launcher also bounds owned process-group cleanup.
Client socket limits are not hard service latency guarantees. On failure keep
all data/logs and inspect actual processes before cleanup; never broad-kill Java
or PostgreSQL, retry a write, or repeat restore into a half-filled target.

Child app/libpq settings are fixed by the helper, retaining only local tool/JDK
and optional private loader paths; unrelated Spring/Java/PG overrides are not
injected. Set JAVA_HOME/PATH from trusted local prerequisites. An ownership guard
is not proof of no other actor: establish no-live/resource ownership externally.
The private guide affinity command changes only the new Bash subshell, not its
parent or host (BASHPID is intentionally used rather than $$).

## Exercise: predict and then compare the exact evidence

1. **Source B0.** Migrate empty source to V4. Log in synthetic Alice with fresh
   CSRF/session fixture. Minimal liveness/readiness must be200UP. Seed only
   CAP-RESTORE stock5/version0; submit one independently keyed qty2 intent201,
   verify canonical body/Location and own GET200. Expect stock3/version1, one
   reservation of2, one CREATED audit and one customer-scoped linked key.
   Stop own app; verify no other client before backup. No warm business writes.
2. **Backup cut-off.** Save B0 all-row JSON (including times/owners/links), complete
   Flyway history/checksum fields and all identity sequence last_value/is_called.
   Run `pg_dump -Fc --no-owner` with explicit private socket/user/source into a
   NEW archive; save SHA256 and successful `pg_restore --list`. Listing/checksum
   alone does not prove recovery. Verify source still equals B0.
3. **Known later work B1.** Restart only own source app with same JAR. Compare
   exact B0 after startup, authenticate anew, then one NEW qty1 key201/read200.
   Expect stock2/version2, two reservations/sum3/audits2/keys2. Preserve this B1
   source unchanged thereafter. Verify the exact returned B1 ID/qty1/key digest/audit SQL link. Record later reservation ID and key digest as
   intentionally absent from backup; do not silently replay it into target.
4. **Actual restore.** Recheck distinct target owner/empty/no-other-client and
   archive hash. Exactly once run `pg_restore --exit-on-error --no-owner
   --no-privileges --single-transaction` with explicit target. No --create,
   --clean, drop/reset, source overwrite or remote connection. Compare target
   **exactly** to B0 for every row, migration/checksum and sequence state; verify
   target has B0's3:1:1:2:1:1, not source B1. Key text is compared by SHA256 in
   JSON to avoid publishing it; actual archive retains exact key text privately.
5. **Restored service.** Same current JAR, new own ready stub/session. Require
   minimal200UP, unchanged full B0 snapshot after Flyway validation/startup,
   retained reservation own GET200. Then one NEW target qty1 intent201/read200;
   ID must exceed B0 ID, stock2/version2/counts2/sum3 and linked key/audit exact.
   Recheck source still B1 and archive unchanged. Sequence usability does not
   mean gap-free IDs. Source B1 and target-new may use the same numeric ID in
   distinct databases: distinguish database, owner/key and lineage, not ID alone.

Worked answer: B0 archive excludes later B1 even though B1 was a confirmed
success in source. Before any target new write, restore equals B0 exactly and
has no B1 row/key. After target-new, target has B0 plus a different new intent,
not an automatic replay of B1. Preserving source and documenting this difference
is the cutoff lesson; do not invent an RPO/RTO, measure production recovery or
claim an older binary is safe with V4. No downgrade/production admission occurs.

## Evidence and honest acceptance boundary

`restore-results.json` records phases, started/completed writes, tool argv/exits/
elapsed, archive hash, cutoff and comparisons. `B0-source.json`,
`B1-source-preserved.json`, `target-restored-B0.json`, `target-after-startup.json`,
`target-after-new-write.json`, `source-final-still-B1.json` preserve independent
SQL snapshots; `sql.log` preserves queries/results. Archive `B0.dump`, its digest,
dump/list/restore stdout/stderr remain private. `http-observations.jsonl`, three
app logs and status-only session log support observed behavior. Three generated
business IDs must match three NONE201 events; finite generated sensitive literals
are checked absent in those app logs, not a universal logging audit. No client
retry is supplied. Unresolved started write or missing comparison remains HOLD.

Each snapshot is a sequence of read-only queries under the isolated idle/quiescent
fixture, not a general concurrent consistent backup protocol. Catalog comparison
covers constraints, indexes and sequence settings, not extensions/privileges or
all schema objects. Explicit Flyway log markers are pinned to this artifact's
known output. TOC checks match exact TABLE/TABLE DATA/SEQUENCE/SEQUENCE SET names
for these five tables/three sequences; they are not arbitrary archive validation.
Status canonical201 observed means a completed HTTP result, not that every later
assertion passed. Started writes without that classification remain unresolved;
no blind replay. Negative status/receipt can coexist with later successful
read-only cleanup; driver exit or parse success alone never means restore PASS.

### Negative exercise and worked interpretation (no failure injection required)

Inspect the preserved reference: livenessUP/readinessDOWN, empty started writes,
empty rows, no dump. Correct answer is INCOMPLETE/stop; do not substitute stock0
or fabricate a B0 checkpoint. For a future run, predict: nonzero/timeout tool =>
preserve stdout/stderr/archive if any, source/target readbacks, no second restore;
changed history/checksum/TOC/join => HOLD; unknown sent write => unresolved and no
replay; archive excludes known B1 => preserve source and reconcile cutoff, not a
claim that B1 was lost globally. These are source-level expected outcomes, not
observed injected failures. Current static checks parse/inspect code and hashes
only; they are neither mocked database success nor a restore simulation.

Keep dump and cluster data containing synthetic keys in private evidence storage,
not Git or public attachments. The helper stops only owned apps/stubs; the caller
must provide PG stop/PID/socket/listener evidence. A successful owner rehearsal
is separate from parent review and independent capstone clean installation. It
cannot replace operations O, real outage/slow readiness checks, older-artifact
compatibility or hosted recovery. Existing frozen narration and original download
history stay unchanged; this is an additive learner companion.

## Actual reference attempt: INCOMPLETE / restore gate HOLD

The one authorized reference rehearsal **did not reach backup or restore**.
Both distinct fresh database ownership/Unix-only/empty/no-other-client/finite
settings guards passed. Same exact JAR/four profiles and CPU20–23/JVM4 were used.
Source migrated to V4 and synthetic login completed. First liveness was200UP
(client0.196630s); first readiness was503DOWN (client0.404659s), so the helper
stopped immediately. The stub was configured ready but recorded zero handled
calls. This does not establish whether scheduling, a pre-dependency failure,
DB/query handling, timeout or another cause was responsible; the minimal health
contract intentionally discloses no internal cause. Do not label it a confirmed
stub outage or a proved200ms timeout. No controls were relaxed or bypassed.

No seed INSERT or business POST ran: started/completed write lists are empty.
The independent failure readback shows empty inventory/reservation/audit/key
tables, successful Flyway1–4 with checksums and all three unused identity
sequences `1:false`. Target remained untouched after its initial empty guard;
no post-failure target query was made. No B0, archive/checksum/list, B1, restore,
restored read or new write result exists. Those sections above are **expected
procedure, not observed success**. The later helper branches (including the current repairs) are source-only and
have not been runtime-validated. Never aggregate earlier persistence/O fixtures
to turn this R result into PASS.

Owned app exited143 through termination, stub stopped, PostgreSQL exited0 with
shutdown confirmation. Both source and target cluster data and all failure logs
were preserved. Parent private handoff records PID/socket/listener stop checks.
A further attempt requires a separate decision; do not automatically rerun,
widen the200ms policy, remove the dependency or repeat restore. No RTO, production
or independent-capstone acceptance follows from this incomplete attempt.
