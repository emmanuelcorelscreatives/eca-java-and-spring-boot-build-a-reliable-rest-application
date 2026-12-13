# Inventory service — staged learner reference

The default build covers lessons 5–13 and reuses the **unchanged pure rules from
lesson 6** with in-memory state. For lessons 14–19, use the separate [opt-in
PostgreSQL lab](docs/postgres.md). Neither is the finished 49-lesson capstone;
keep all practice on loopback with synthetic data.

## Setup (no services or paid resources required)

1. Install a trusted JDK **21** for your OS. Set `JAVA_HOME` to the JDK directory
   and put its `bin` on `PATH`. Confirm `java --version` and `javac --version`.
2. Open a terminal in this `inventory-service` directory (the one with `pom.xml`).
3. POSIX: `./mvnw --version`, then `./mvnw -B -ntp clean verify`.
   Windows PowerShell: `.\mvnw.cmd --version`, then
   `.\mvnw.cmd -B -ntp clean verify`.
4. First use requires HTTPS access to Maven Central and a writable Maven cache.
   No globally installed Maven is needed. Maven **3.9.16** is pinned with a
   distribution checksum; Spring Boot **4.1.2** is pinned in the POM.
   POSIX wrapper bootstrap requires `unzip` and `sha256sum` or `shasum`.
5. Expect `BUILD SUCCESS`, **11 tests**, no failures/errors/skips, and
   `target/inventory-service-0.1.0-SNAPSHOT.jar`. Record your actual results in
   [ENVIRONMENT.md](ENVIRONMENT.md), not the supplied expectations.

On Linux, bound the first run with
`timeout --kill-after=10s 240s ./mvnw -B -ntp clean verify`.
Surefire bounds a test JVM at 90 seconds; HTTP calls have 5-second deadlines,
and the finite concurrency test has a 10-second deadline. Downloads may need
more time on a slow connection; distinguish a timeout from a failing assertion.

## Run and stop

```sh
java -cp target/classes com.example.inventory.InventoryExample
java -cp target/classes com.example.inventory.InventoryRuleChallenge
java -jar target/inventory-service-0.1.0-SNAPSHOT.jar
```

The first command prints `First: reserved=3, remaining=5`, `Source stock: 8`,
`Second: reserved=4, remaining=1`, then `INSUFFICIENT_STOCK` and `UNKNOWN_SKU`
rejections. The second ends `Summary: 7 passed, 0 failed` and fails nonzero
if a check disagrees.

The default in-memory service binds **127.0.0.1, random free port**. For
this exercise, start a fresh process and use the port printed in its startup
log. In a second terminal, set the loopback origin below, replacing `49123`
with your actual port.

**Ubuntu Bash** — read stock, then submit one reservation:

```bash
BASE=http://127.0.0.1:49123
curl --max-time 5 -i "$BASE/api/inventory/PEN-01"
curl --max-time 5 -i "$BASE/api/reservations" -H 'Content-Type: application/json' \
  -d '{"sku":"PEN-01","quantity":3}'
```

Only after a `201`, copy the relative `Location` path from that response.
Run the following in the same Bash terminal; enter the path at the prompt. Do not
assume the reservation ID is `1` or resend the POST to get the header again.

```bash
printf 'Location from the 201 response: '
IFS= read -r LOCATION
if [[ ! $LOCATION =~ ^/api/reservations/[0-9]+$ ]]; then
  printf '%s\n' 'Invalid Location; no follow-up requests sent. Do not resend the POST.' >&2
else
  curl --max-time 5 -i "$BASE$LOCATION"
  curl --max-time 5 -i "$BASE/api/inventory/PEN-01"
  curl --max-time 5 -i "$BASE/actuator/health"
fi
```

Windows PowerShell equivalent: use `Invoke-WebRequest` with `ConvertTo-Json`
for the POST body, then read `Headers['Location']` from that response and
validate the same relative numeric-ID path before the GET.

On a fresh process, expect stock 10 initially and 7 after one successful
reservation for 3. The GET to the returned Location should be `200` with the
same reservation ID, SKU and quantity as the POST response body.
If the POST times out or returns anything other than `201`, record what happened
and stop the exercise without resending it; a timeout does not prove no write.
Ctrl-C stops **your own** process. Restart deliberately resets every reservation
and stock to ten: it is **not recovery**. Never point these commands at Studio.

Profile comparison: pass `--spring.profiles.active=local` to the jar for 8081,
`test` for 8082, `deploy` for 8090. Stop each own process before the next and
choose `--server.port=0` if a port is busy. These names do not enable security or
deployment. Loopback binding remains. Avoid copying the older 8080 examples
without adapting their origin.

## Current course progression

Use the [complete lab/solution map](docs/course-lab-map.md) and
[exact download reconciliation map](docs/download-map.json). Scoped later
readiness/correlation/load/O observations do not turn the whole course into a
validated capstone. Restore R is INCOMPLETE; its current helper repairs are
static-only and do not authorize a run. Preserve historical failed evidence.

## What to study next

- [Canonical HTTP contract](docs/api-contract.md)
- [Exercises, expected checks, and solution map](docs/exercises.md)
- [Lessons 14–19: PostgreSQL lab](docs/postgres.md)
- [Lessons 20–25: reliability lab](docs/reliability.md)
- [Lessons 26–31: session and ownership lab](docs/security.md)
- [Lessons 32–37: unified testing strategy](docs/testing.md)
- [Health/readiness](docs/readiness.md), [safe correlation](docs/correlation.md)
- [Bounded workload](docs/load45.md), [combined operations O](docs/capops.md)
- [Restore R — incomplete reference, expected procedure](docs/restore.md)
- [Scope and continuation requirements](docs/coverage.md)

`InventoryRulesTest`: six rule tests; `InventoryServiceTest`: two sequential and
bounded single-process concurrency tests; `HttpContractTest`: three real loopback
HTTP tests (one includes the entire rejection/success matrix). A synchronized
map is not a database transaction or a distributed concurrency guarantee.

Optional packaged-jar smoke check (Python 3, standard library only):
`python3 scripts/smoke.py`. It starts its own random-port loopback process,
checks fresh stock, creation, Location, updated stock and health, and stops that
exact process in a `finally` block. Startup is bounded at 75 seconds and each
HTTP request at 5 seconds. Use this after building; it does not keep a server
running or verify persistence/security/recovery.
