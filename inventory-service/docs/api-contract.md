# Stage 2 canonical contract

All routes are relative to the loopback origin printed by this service. This
reconciles the lesson 9 draft (`itemId`/`availableQuantity`/string IDs) with the
later lesson 12 `sku`/`available`/numeric-ID example. Use **these** fields for
this runnable project; the earlier proposed draft is not a second supported API.

| Request | Expected response |
|---|---|
| GET /api/inventory/PEN-01 (fresh process) | 200 `{"sku":"PEN-01","available":10}` |
| POST /api/reservations with `{"sku":"PEN-01","quantity":3}` | 201 `{"id":1,"sku":"PEN-01","quantity":3}`, Location `/api/reservations/1` |
| GET that Location | 200 with the same reservation |
| GET /api/inventory/PEN-01 after that POST | 200, available 7 |
| Unknown SKU or reservation | 404, code `NOT_FOUND` |
| Valid positive quantity above remaining stock | 409, code `INSUFFICIENT_STOCK` |
| Missing/null/blank sku, missing/null/zero/negative quantity, sku longer than 64 | 400, code `VALIDATION_FAILED` |
| Broken JSON, null/array body, wrong quantity type, numeric string, fraction, unknown property | 400, code `INVALID_REQUEST` |
| Non-numeric reservation path ID | 400, code `INVALID_REQUEST` |
| GET /actuator/health | 200, status `UP`; no components/details; optional health-group metadata |
| GET /actuator/env | 404 (not exposed) |

JSON quantities and IDs are whole numbers. The default memory profile has no list route. The [opt-in PostgreSQL lab](postgres.md)
adds `GET /api/inventory` (up to 20 `{sku, available}` objects ordered by row ID),
without changing the three existing routes. In the lab, 10 is a synthetic
fixture value, and numeric IDs need not be contiguous.
Responses use JSON. Exact timestamps, server port, header ordering, validator
message ordering, and exception text are not contract fields.

Validation response:
```json
{"code":"VALIDATION_FAILED","message":"Request validation failed","path":"/api/reservations","violations":[{"field":"quantity","message":"must be greater than 0"}]}
```
Other application errors keep the same four fields with an empty violations
array. Framework errors outside these routes are not promised this envelope.
All rejected reservation requests leave stock unchanged. A new successful POST
without a key creates a new reservation. The PostgreSQL continuation adds an
optional `Idempotency-Key`: exact matching payload replays 201/body/Location;
different payload returns 409 `IDEMPOTENCY_CONFLICT`. Memory mode rejects keys
with 400. See the [complete policy and limits](reliability.md).
There is no authentication/authorization; only local synthetic practice is safe.

## Optional secured session profile

With `postgres,secured`, the three existing routes retain their JSON shapes but
require authentication; reservation POST requires customer role and CSRF token,
and reservation GET requires owner or operator (cross-owner404). Inventory list
is operator-only. Durable keys are customer-scoped by forward V4; earlier
unsecured exercises keep the synthetic `local-learner` namespace. See the
[session/ownership guide](security.md) for exact local limits and fixture setup.
