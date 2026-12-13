# Lessons 26–31: defensive local session/ownership lab

Use this only with synthetic data, the opt-in PostgreSQL build and an isolated,
already-owned private Unix-socket database. It is a worked defensive example,
not a public identity provider, penetration test or deployment recipe. The
unsecured earlier lesson profiles remain clearly labeled historical baselines.

## Setup and bounded verification

Prerequisites: JDK21, Maven wrapper, Python3 and the previous PostgreSQL socket
lab. Stop your own earlier application before continuing. Confirm no other live
producer is using the selected private database; inspect resource headroom and
its PostgreSQL `listen_addresses` (must be empty). Do not connect to a shared or
production database, start a global service, or replace existing rows/receipts.

```sh
./mvnw -B -ntp -Ppostgres clean verify
# Use your existing private socket FILE, not TCP or a socket directory:
export INVENTORY_PG_VERIFY=private-socket
export INVENTORY_PG_SOCKET=/your/private/socket/.s.PGSQL.5432
python3 -B scripts/postgres/security_lab.py NEW_PRIVATE_EVIDENCE_DIRECTORY
```

The standalone runner defaults to `inventory_reliability` on that socket.
For an already provisioned uniquely named private fixture, set
`INVENTORY_TEST_RELIABILITY_DB` to its exact owned database name before invoking
the runner. It must already have successful V1–V3 or V1–V4 history; the
standalone runner cannot start from an empty database. Never select a retained
successful fixture just because it matches the default. This security-only
entrypoint does not require replaying the full testing suite.
The [unified testing suite](testing.md) instead supplies its own unique DB name. It checks TCP is
disabled, records prior counts, applies forward V4 on app startup, preserves
legacy owners and adds exactly one randomly named synthetic inventory fixture.
It does not create, drop or clear a database. It uses random loopback application
ports, bounded HTTP/startup waits, and stops its own application. The HTTP
receipt records only actor label, method, path and status; SQL evidence is
separate. The application log is checked separately as described in Lesson 28.
Keep failed logs; do not claim
PASS unless the final line and SQL assertions agree. The script leaves its
successful synthetic records as auditable evidence rather than deleting them.

Maven's original migration test is skipped without explicit private-socket
verification. That fresh-upgrade test requires an empty `inventory_prior`;
**do not point it at your populated saved database**. This security batch instead
checks the actual populated V3→V4 upgrade. Rebuilding with `clean` affects only
local build output, not saved SQL files or database data.

## Lesson 26 — supported session identity flow

Spring Security form login authenticates three in-memory **synthetic** fixture
users: alice/customer, bob/customer and operator/operator. The framework's
password encoder hashes their runtime passwords. Passwords come only from
`LAB_ALICE_PASSWORD`, `LAB_BOB_PASSWORD`, `LAB_OPERATOR_PASSWORD`; the profile
fails if missing, equal or shorter than16 characters. No default credential is
committed. The automated fixture generates distinct random passwords in memory,
passes them in the child process environment, and does not write their values.

For manual practice, obtain distinct synthetic secrets using a local password
manager or hidden terminal input and export the three environment variables;
do not paste secrets into shell history, Git, arguments or evidence. Run the jar
with `--spring.profiles.active=postgres,secured` and the private socket settings
from the PostgreSQL guide. Unset fixture variables afterwards. Process
environments still require a trusted local account; they are not a vault.

The same-origin client first GETs `/csrf`, POSTs URL-encoded username/password
and that token to `/login`, and obtains an HttpOnly, SameSite=Strict session
cookie. Authentication rotates the session identifier. GET `/session` returns
only the authenticated username. POST `/logout` with the CSRF token invalidates
the session. Anonymous API/session requests return401; invalid login401;
successful login/logout204. Sessions are process-local with10-minute idle expiry,
not durable or shared across app instances. Never save cookie/token values in
shared evidence. Restarting the app requires a new login, not password recovery.

## Lesson 27 — role and row ownership exercise

Predict this matrix before using the provided verification runner:

| Caller / operation | Expected |
|---|---|
| Anonymous reads a protected item or `/session` |401|
| Alice or Bob reads an item |200|
| Customer GET `/api/operator/inventory` or inventory list |403|
| Operator GET `/api/operator/inventory` |200, bounded first20|
| Operator POST a customer reservation with valid CSRF |403|
| Alice POSTs own valid reservation with CSRF |201 + existing canonical JSON/Location|
| Alice GETs own Location; operator GETs that Location |200|
| Bob GETs Alice's reservation, or Alice GETs Bob's |404, same as not found|

**Worked solution:** `LabSecurity` authorizes route/method roles;
`CallerIdentity` supplies the trusted customer identity to the transaction and
checks reservation owner before a transfer record is returned. The request DTO
does not contain `customer_id`, roles or credentials. Ownership comes from the
authenticated session, not from a JSON field or user-supplied header. The operator
is read-only in this bounded lesson, not automatically a customer or stock editor.
The same service checks protect future callers that reuse this service method.

V4 adds `customer_id` to the durable request-key table and changes its primary
key to `(customer_id,request_key)`. Existing keys are preserved under
`local-learner`; existing reservation owners are never relabeled Alice or Bob.
The reservation-ID uniqueness constraint remains. Same customer/key/payload
replays201; same customer/key with a changed payload remains409. Alice and Bob
can use the same key independently without sharing reservation identities.

**Worked check:** each reserves two from the single five-unit synthetic fixture
using the same key. Expect two separate reservation IDs, two audits, two scoped
keys, final stock1, and customer list `alice,bob`. Alice's replay changes no count.
Cross-owner reads return404. No old owner/reservation/key count is reduced.

## Lesson 28 — sensitive runtime values

Explain why the random password fixture is not a secret to commit and why a
log containing only401/403 is preferable to one echoing credential bodies.
`application-secured.properties` suppresses framework debug/SQL logging and
contains no literal fixture password. `LabSecurity` binds runtime values and
keeps encoded passwords in its in-memory user store; raw synthetic values still
exist in the runner, child environment and supported login form. Environment
injection is not secret erasure or a vault. In the `postgres,secured` baseline
the only anonymously permitted management path is the exact aggregate health
path; the later
opt-in `readiness` profile adds exact liveness/readiness paths, not an actuator
wildcard. The operator environment-route request is denied with403. The runner
checks literal absence of its generated passwords, collected session identifiers
and CSRF tokens in that run's `secured.log` after its child stops. This is not
a complete log-redaction audit or a guarantee about unrelated tooling.

## Lesson 29 — request protection and transport assumptions

- CSRF remains enabled for login, logout and state-changing requests. An
  authenticated reservation POST without the session's token returns403 before
  changing business state. Do not disable CSRF to make a session-client test pass.
- No cross-origin site is allowed. A synthetic loopback origin preflight receives
  403 and no Access-Control-Allow-Origin. This is policy verification, not exploit
  reproduction. CORS is a browser boundary, not authentication or ownership.
- Existing bean validation and strict JSON parsing remain. Authenticated quantity0
  returns400 with no stock change. No unsafe payload or vulnerability test needed.
- The fixture binds127.0.0.1 and uses plain HTTP **only locally**. Secure-cookie=false
  permits this local demonstration; it is explicitly not safe for public transport.
  Public TLS termination, Secure cookies, identity provider, MFA, distributed
  sessions, production rate limiting and account lifecycle are outside this batch.

## Lessons 30–31 — learner work and review

1. Draw the session sequence and predict identity/role/owner outcomes above.
2. Follow the worked source in `security/{LabSecurity,CallerIdentity,SessionController,
   OperatorController}.java`, the service's trusted customer argument and V4.
3. Execute `security_lab.py` only after the saved private database/no-live guards.
   Preserve actual401/403/404/200/201/204 evidence and SQL ownership/count evidence.
4. Compare expected vs actual in a worksheet: actor, route, expected status, actual
   status, committed stock/reservation/audit/key counts, code revision and log path.
   Leave unexecuted observations unknown. Never paste passwords/cookies/tokens.
5. Explain the need for both route roles and row ownership, why missing versus
   another customer's ID yields the same404, and why durable keys need owner scope.

### Expected versus observed content review

The reference status recorder stores actor/method/path/status, not raw bodies.
Allowed reservation reads are compared with the original body in memory. The
operator list succeeds with200; the first20 bound comes from the service source,
not a twenty-first-row check in this runner. Denied cross-owner reads are checked
for404 and customer operator-list reads for403, but their response bodies are
**not asserted or retained**. Expected absence of a reservation representation
or inventory list in a denied response remains **unverified**, including the
later lesson34 proposed denied-representation assertion. No observed disclosure
or correction is established by these status-only results.

For lesson31, complete a worksheet with caller, known fixture route, expected
status, expected content category, observed status, actual content assertion,
receipt and limit. The worked rows are owner/operator reservation200 with body
equality, other customer404/status-only, customer operator list403/status-only,
operator list200/status-only. Leave denied-content observation unverified when
reviewing the reference. No new runtime is implied by filling the worksheet.
Use only fixture-owned known resources; no discovery, bypass or permissive
variants. If no defect was observed, write “no demonstrated defect; content
verification remains incomplete,” not a manufactured repair. Allow about80
additional practice minutes, separate from the lesson narration.

The populated V3→V4 preservation observation belongs to the earlier dedicated
security run. A later combined run whose security stage starts at V4 verifies
legacy preservation and the new workflow, not another V3→V4 transition. An
idle timeout is configured at10 minutes; the reference did not wait for expiry.
Session identifier rotation, selected cookie attributes, and explicit logout
were actually asserted.
Do not turn a historical scoped fixture PASS into a latest whole-tree rerun,
public security assessment, browser test or independent learner acceptance.

The supplied complete implementation is the worked solution; reimplement one
boundary on a separate learner branch if practicing independently. Do not weaken
checks or reproduce vulnerabilities. This lab is not full-course acceptance.
