# Java and Spring Boot: Build a Reliable REST Application

Emmanuel Corels Academy

Move from Java programming into practical back-end engineering by building one coherent inventory-reservation service. You will implement the rules, expose and document its REST API, add PostgreSQL persistence, protect concurrent reservations, secure access, and assemble a test suite. The course finishes with an operational check and a handover that makes the service’s behavior and limits reproducible. Video instruction totals 16 hours; independent practice and project work are additional.

## Using these materials

Work through the modules in order. Each lesson page identifies its objective and supplied resources. Read setup instructions in each resource before running commands; examples can be lesson-specific rather than parts of one runnable application. Use an isolated practice environment and synthetic data, not production credentials or systems. Cloud and hosted-service exercises may incur charges; review prerequisites and cleanup instructions first.

Expected results in exercises are expectations, not a claim that a test was executed on your machine. Retain your observations and compare them with the stated checks.

## Runnable learner build

Start with [inventory-service/README.md](inventory-service/README.md) for JDK 21,
the pinned Maven wrapper, actual source files, expected exercises and bounded
tests. This reconciles conflicting standalone Stage 1–2 snippets while reusing
the lesson 6 pure rules. Use its [canonical contract](inventory-service/docs/api-contract.md)
and continue with the [opt-in PostgreSQL lab](inventory-service/docs/postgres.md)
for lessons 14–19. See the [coverage limits](inventory-service/docs/coverage.md);
continue with [lessons 20–25 reliability](inventory-service/docs/reliability.md).
Use the [defensive session/ownership lab](inventory-service/docs/security.md) for
lessons26–31. Continue with the [lessons32–37 testing strategy](inventory-service/docs/testing.md).
Later local health/correlation/load/combined-operations exercises have scoped
observations; use the [current complete lab and solution map](inventory-service/docs/course-lab-map.md).
Restore R and independent capstone acceptance remain incomplete; local receipts
do not prove public deployment or production recovery.
Original resources below are retained for reference, not silently overwritten.

## Curriculum

### 1. Opening orientation

- [1. Course Introduction and Landing-Page Video](modules/01/lessons/01-course-introduction-and-landing-page-video/README.md)

### 2. Stage 1: Modern Java foundations

- [2. Types and records](modules/02/lessons/02-types-and-records/README.md)
- [3. Collections and streams](modules/02/lessons/03-collections-and-streams/README.md)
- [4. Exceptions and resource handling](modules/02/lessons/04-exceptions-and-resource-handling/README.md)
- [5. Build and dependencies](modules/02/lessons/05-build-and-dependencies/README.md)
- [6. Guided build: Modern Java foundations](modules/02/lessons/06-guided-build-modern-java-foundations/README.md)
- [7. Challenge and review: Modern Java foundations](modules/02/lessons/07-challenge-and-review-modern-java-foundations/README.md)

### 3. Stage 2: Spring Boot and REST

- [8. Dependency injection](modules/03/lessons/08-dependency-injection/README.md)
- [9. Routing and serialization](modules/03/lessons/09-routing-and-serialization/README.md)
- [10. Validation](modules/03/lessons/10-validation/README.md)
- [11. Configuration profiles](modules/03/lessons/11-configuration-profiles/README.md)
- [12. Guided build: Spring Boot and REST](modules/03/lessons/12-guided-build-spring-boot-and-rest/README.md)
- [13. Challenge and review: Spring Boot and REST](modules/03/lessons/13-challenge-and-review-spring-boot-and-rest/README.md)

### 4. Stage 3: Persistence and migrations

- [14. JPA entities](modules/04/lessons/14-jpa-entities/README.md)
- [15. Repository queries](modules/04/lessons/15-repository-queries/README.md)
- [16. Schema migrations](modules/04/lessons/16-schema-migrations/README.md)
- [17. Transaction boundaries](modules/04/lessons/17-transaction-boundaries/README.md)
- [18. Guided build: Persistence and migrations](modules/04/lessons/18-guided-build-persistence-and-migrations/README.md)
- [19. Challenge and review: Persistence and migrations](modules/04/lessons/19-challenge-and-review-persistence-and-migrations/README.md)

### 5. Stage 4: Concurrency and reliability

- [20. Optimistic and pessimistic locks](modules/05/lessons/20-optimistic-and-pessimistic-locks/README.md)
- [21. Idempotency](modules/05/lessons/21-idempotency/README.md)
- [22. Retries](modules/05/lessons/22-retries/README.md)
- [23. External dependencies](modules/05/lessons/23-external-dependencies/README.md)
- [24. Guided build: Concurrency and reliability](modules/05/lessons/24-guided-build-concurrency-and-reliability/README.md)
- [25. Challenge and review: Concurrency and reliability](modules/05/lessons/25-challenge-and-review-concurrency-and-reliability/README.md)

### 6. Stage 5: Security and configuration

- [26. Authentication](modules/06/lessons/26-authentication/README.md)
- [27. Authorization](modules/06/lessons/27-authorization/README.md)
- [28. Secret handling](modules/06/lessons/28-secret-handling/README.md)
- [29. Request protection](modules/06/lessons/29-request-protection/README.md)
- [30. Guided build: Security and configuration](modules/06/lessons/30-guided-build-security-and-configuration/README.md)
- [31. Challenge and review: Security and configuration](modules/06/lessons/31-challenge-and-review-security-and-configuration/README.md)

### 7. Stage 6: Testing strategy

- [32. Unit tests](modules/07/lessons/32-unit-tests/README.md)
- [33. Integration tests](modules/07/lessons/33-integration-tests/README.md)
- [34. HTTP contract tests](modules/07/lessons/34-http-contract-tests/README.md)
- [35. Concurrency tests](modules/07/lessons/35-concurrency-tests/README.md)
- [36. Guided build: Testing strategy](modules/07/lessons/36-guided-build-testing-strategy/README.md)
- [37. Challenge and review: Testing strategy](modules/07/lessons/37-challenge-and-review-testing-strategy/README.md)

### 8. Stage 7: Operations and release

- [38. Health endpoints](modules/08/lessons/38-health-endpoints/README.md)
- [39. Logging and metrics](modules/08/lessons/39-logging-and-metrics/README.md)
- [40. Packaging](modules/08/lessons/40-packaging/README.md)
- [41. Recovery](modules/08/lessons/41-recovery/README.md)
- [42. Guided build: Operations and release](modules/08/lessons/42-guided-build-operations-and-release/README.md)
- [43. Challenge and review: Operations and release](modules/08/lessons/43-challenge-and-review-operations-and-release/README.md)

### 9. Stage 8: Capstone service handover

- [44. Acceptance review](modules/09/lessons/44-acceptance-review/README.md)
- [45. Load check](modules/09/lessons/45-load-check/README.md)
- [46. Runbooks](modules/09/lessons/46-runbooks/README.md)
- [47. Release review](modules/09/lessons/47-release-review/README.md)
- [48. Guided build: Capstone service handover](modules/09/lessons/48-guided-build-capstone-service-handover/README.md)
- [49. Challenge and review: Capstone service handover](modules/09/lessons/49-challenge-and-review-capstone-service-handover/README.md)
