Java and Spring Boot: Build a Reliable REST Application — Lesson 9: Routing and serialization
Resource: docs/api-contract.md
Purpose: A copyable contract draft for the planned inventory and reservation routes and their successful JSON exchanges.

# Inventory and reservation API contract

Example values illustrate successful exchanges, not captured responses. Paths below are relative to the service origin.

## Routes

| Method and path | Purpose |
| --- | --- |
| GET /api/inventory/{itemId} | Read one inventory item. |
| POST /api/reservations | Create a reservation. |
| GET /api/reservations/{id} | Read one reservation. |

The text inside braces is a path placeholder. For example, `GET /api/inventory/PEN-001` supplies `PEN-001` as `itemId`.

## Read an inventory item

Request:

```http
GET /api/inventory/PEN-001
Accept: application/json
```

No request body.

Successful response:

```http
200 OK
Content-Type: application/json
```

```json
{"itemId":"PEN-001","availableQuantity":8}
```

`itemId` is a string. `availableQuantity` is a whole-number count of available units. The value `8` is example data.

## Create a reservation

Request:

```http
POST /api/reservations
Content-Type: application/json
Accept: application/json
```

```json
{"itemId":"PEN-001","quantity":2}
```

`itemId` is a string and `quantity` is a whole-number count of requested units. The client does not supply the reservation `id` or `status`.

Example successful response:

```http
201 Created
Location: /api/reservations/rsv-101
Content-Type: application/json
```

```json
{"id":"rsv-101","itemId":"PEN-001","quantity":2,"status":"CONFIRMED"}
```

`id`, `itemId`, and `status` are strings; `quantity` is a number. The `id` in the body matches the final path segment in `Location`. The example values describe one successful creation; they are not fixed inventory or reservation values.

## Read a reservation

Request:

```http
GET /api/reservations/rsv-101
Accept: application/json
```

No request body.

Successful response:

```http
200 OK
Content-Type: application/json
```

```json
{"id":"rsv-101","itemId":"PEN-001","quantity":2,"status":"CONFIRMED"}
```

The successful read uses the same reservation response fields as the successful creation.

## Proposed Java transfer shapes

These record declarations describe boundary shapes; they are not implemented endpoints.

```java
record InventoryResponse(String itemId, int availableQuantity) {}
record CreateReservationRequest(String itemId, int quantity) {}
record ReservationResponse(String id, String itemId, int quantity, String status) {}
```

## Spring MVC mapping notes

- `GET /api/inventory/{itemId}`: `@GetMapping`; read the path value with `@PathVariable`.
- `POST /api/reservations`: `@PostMapping`; read the JSON body with `@RequestBody`.
- `GET /api/reservations/{id}`: `@GetMapping`; read the path value with `@PathVariable`.
- For successful creation, `ResponseEntity` can carry `201 Created`, the `Location` header, and the reservation response body.


Verified course plan date: 2026-11-04