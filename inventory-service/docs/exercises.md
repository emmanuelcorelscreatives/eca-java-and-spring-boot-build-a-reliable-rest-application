# Learner exercises and reference checks

Predict first, run second, record actual stdout/status/JSON and your revision.
Reference files are complete working solutions, not unfinished TODOs. For a
challenge, create a learner branch and reimplement the named method from the
contract before comparing with the committed reference. Never alter production.

## Lessons 2–7: Java rules

1. In `InventoryRules.reserve`, calculate a new immutable stock record without
   changing the input map. Reject empty/unknown stock with `UNKNOWN_SKU`, and a
   quantity above stock with `INSUFFICIENT_STOCK`. `ReservationIntent` rejects
   nonpositive quantities and blank SKU at construction.
2. Run `./mvnw -Dtest=InventoryRulesTest test`. Expected: six tests pass. Cases:
   8−3=5 with source still 8; 8−8=0; 8−1=7; 9 against 8 fails and source stays 8;
   empty/unknown inventory fail; invalid record construction fails.
3. Run `InventoryExample` and `InventoryRuleChallenge` as in the setup guide.
   These use the same rule API; do **not** paste the older lesson 7 mutable-map
   constructor or the lesson 12 static `afterReservation` over this rule.
4. Add the two-step case 1−1=0 followed by another request for 1; expect shortage
   and unchanged zero. Reference approach: carry `decision.updatedStock()` into
   a new map between decisions. The rule itself never commits state.

**Negative control:** temporarily change the rule subtraction to addition in a
learner branch, run the focused test, and verify failure. Restore subtraction
and rerun; never record a red build as acceptance.

## Lessons 8–13: constructor wiring, HTTP, validation, profiles

1. Follow constructor injection from controller to service. Trace the same
   `InventoryRules.reserve` decision before the service updates its private map.
2. Send a valid reservation and then GET Location; expected 201 then 200 with
   equal JSON. Read inventory before/after; 10−3=7 on a fresh process.
3. Send zero, missing quantity, missing SKU, malformed JSON, wrong-type quantity,
   and quantity above stock. Expected 400/400/400/400/400/409, unchanged stock.
   Unknown SKU is 404. Match stable fields in `api-contract.md`.
4. Run `./mvnw -Dtest=HttpContractTest test`: three tests including real loopback
   requests. Run `./mvnw -Dtest=InventoryServiceTest test`: two tests including
   20 concurrent requests against ten units; exactly ten succeed, ten reject.
5. Compare local/test/deploy profile port settings, then override with port 0.
   Record the actual profile/port and stop your process after each observation.

## Lessons 14–19: opt-in PostgreSQL

Use the [persistence lab](postgres.md) for JPA mapping, a bounded projection,
Flyway fresh/upgrade checks, durable HTTP results and real insert rollback.

## Lessons 32–40: testing and packaging bridge (not full stage completion)

Run `./mvnw clean verify`, then run the jar on loopback. Explain why a unit test
alone cannot prove JSON conversion/validation, why one-process concurrency does
not prove PostgreSQL locking, and why restart-to-seed is not durable recovery.
Health must not expose components/details. Save real test XML and HTTP exchanges
in your own ignored `evidence/` directory. Expected: eleven tests, zero failures.

## Solution navigation

- Domain records and pure decision: `src/main/java/com/example/inventory/`
  `StockItem`, `ReservationIntent`, `ReservationDecision`, `InventoryRules`.
- State update and local serialization: `InventoryService`.
- Route/201 Location mapping: `InventoryController`.
- Boundary constraints: `ReservationRequest`; stable error envelopes: `ApiErrors`.
- Rule, service, and HTTP checks: matching classes under `src/test/java/`.

For each exercise submit expectation, actual result, relevant code diff, failing
negative control if used, restored passing result, and remaining limits. Do not
substitute these expectations for observed evidence.
