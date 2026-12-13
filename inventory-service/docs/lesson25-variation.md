# Lesson 25 — independent 3 / 3 scarcity worksheet

This companion supplies the changed-input run described by the lesson. The
ordinary [reliability lab](reliability.md) still uses 4 / 4 and its separate
DUP fixture; its defaults, scripts and evidence are unchanged. The new
entrypoint does **not** call either complete suite. It reuses the known PESS
label on a **new row in a new database** so the existing narrow state and lock
helpers accept it. It does not import/run the original race function.

## Setup (ordinary learner account, Linux)

Use JDK21, Maven wrapper, Python3, local PostgreSQL16+ tools and an isolated
practice workstation. Verify there is no live producer or other user of the
selected resources. Reserve at least 1 GiB available memory and 1 GiB disk
(space for dependencies/build separately). No shared/production cluster,
system service, remote endpoint or real user account. Keep every attempt's
logs; never reset an older lab. If local provisioning is not available, finish
the prediction and reference comparison without claiming a run.

From `inventory-service/`, build the opt-in app without running the earlier
suite: `./mvnw -B -ntp -Ppostgres clean package -DskipTests`. This packages the
app for the exercise; it is **not** evidence that any tests passed. Use a short
private local filesystem path for the PostgreSQL socket. If server commands
are not on PATH, use your existing local PostgreSQL server bin directory
(e.g. the matching directory reported by `pg_config --bindir`).

Run the following in a fresh Bash subshell on the practice machine only.
This starts and stops only the newly created learner cluster. The trap stops
it on exit and keeps data and logs. Review the path before proceeding.

```bash
(
  set -euo pipefail
  umask 077
  work=$(mktemp -d "${TMPDIR:-/tmp}/l25.XXXXXXXX")
  mkdir -m 700 "$work/socket"
  printf 'Private work/evidence root: %s\n' "$work"
  initdb -D "$work/db" -U learner --auth-local=trust --auth-host=reject \
    >"$work/initdb.log" 2>&1
  trap 'pg_ctl -D "$work/db" -m fast -w -t 25 stop >>"$work/cluster-stop.log" 2>&1' EXIT
  pg_ctl -D "$work/db" -l "$work/postgres.log" -w -t 30 \
    -o "-c listen_addresses= -c unix_socket_directories='$work/socket' -p 5432" start
  db=$(python3 -c 'import secrets; print("course18_l25_" + secrets.token_hex(8))')
  createdb -w -h "$work/socket" -p 5432 -U learner "$db"
  export INVENTORY_PG_VERIFY=private-socket
  export INVENTORY_PG_SOCKET="$work/socket/.s.PGSQL.5432"
  export INVENTORY_TEST_RELIABILITY_DB="$db"
  # Set only after confirming ownership, no other client/producer and headroom.
  export INVENTORY_L25_NEW_OWNED_CLUSTER=confirmed
  python3 -B scripts/postgres/lesson25_variation.py "$work/evidence" \
    2>&1 | tee "$work/variation-driver.log"
)
```

Start with a clean learner shell, without unrelated `PG*`, `SPRING_*`,
`SERVER_*`, Java injection or inventory overrides. `.s.PGSQL.5432` is a private
**socket file**, not a TCP listener. The owned app and ready stub use ephemeral
loopback HTTP ports. The driver enforces a fresh generated DB name, ownership
of the socket and its owner-only directory, socket transport with empty
`listen_addresses`, expected DB owner, no other clients, no existing tables,
resource headroom and an unused evidence directory. These automated guards do
not replace the learner's ownership and no-live checks. Do not retry on the
same database when the group has partially run.

## Prediction, worked answer and observation

Use distinct keys `lesson25-a` and `lesson25-b`, quantity 3 each. Predict the
outcome without selecting a winner. In the committed-state column use stock,
version, reservation, audit, and linked key counts in that order.

| Step | Expected / worked result | Your observed result |
|---|---|---|
| Hold the seeded PESS row and start both requests | Two real locking SELECT waiters in the owned DB before release | ___ |
| Release own holder; collect both responses | Unordered 201 and 409 `INSUFFICIENT_STOCK`; one ID/Location from the winner | ___ |
| Check committed SQL | `2:1:1:1:1`; committed quantity sum 3, since 5 − 3 = 2 | ___ |
| Replay the known winner's exact key and fields | 201, same body/ID and Location; same state | ___ |
| Reuse only the winner's key with quantity 2 | 409 `IDEMPOTENCY_CONFLICT`; same state | ___ |

**Observed in a separate reference run of this variation:** a private Unix-only
PostgreSQL fixture and loopback ready stub produced two locking SELECT waiters,
one 201 and one 409 `INSUFFICIENT_STOCK`, state `2:1:1:1:1`, and committed
quantity sum 3. The winner replay reproduced the body and Location; changing
that key's quantity to 2 gave 409 `IDEMPOTENCY_CONFLICT` with the same committed
state. The launcher, owned app, stub and cluster completed cleanup. This was a
scoped private launcher run, not proof of independent learner execution or
platform support. It did not restart the app during the variation or run either
complete suite. Keep your own observed column empty until you have evidence.

**Different references:** the original 4 / 4 PESS comparison gave two waiters,
201/409 and `1:1:1:1:1`; the separate DUP/2 fixture checked durable replay after
an app restart. Neither substitutes for the changed-input case. For your run,
retain `variation.json`, `sql.log`, `reliability-http.jsonl` and the driver/cluster
logs. Match winning IDs and Location using both 201 responses; do not count both
as writes. Allow about 80 additional practice minutes for setup/predictions,
contention, replay/conflict, SQL reconciliation and cleanup/review.

If both waiters are not seen within the bounded observation window, record an
incomplete contention check even if the responses look plausible. If a timeout
or another response occurs, keep it exact and compare committed state before
calling it a shortage. Do not widen limits, disable controls, duplicate the
whole suite or reuse existing data to obtain a green result. Check that the
owned JVM and cluster stopped; retain actual receipts and note any limits.
