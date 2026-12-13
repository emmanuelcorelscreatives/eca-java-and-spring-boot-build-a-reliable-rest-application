# 5. Build and dependencies

[Course index](../../../../README.md)

## Learning objective

Create a repeatable Java project layout with a documented build configuration.

## Runnable continuation

Use the [canonical app setup and run guide](../../../../inventory-service/README.md#setup-no-services-or-paid-resources-required), including the committed wrapper and complete Maven/source tree.
From the checkout root, `cd inventory-service` (not this lesson directory);
follow its JDK 21 setup and POSIX `./mvnw` / PowerShell `.\mvnw.cmd` commands.
The scaffold below is an older standalone project, not a drop-in replacement
for the current POM or sources. The clean-build checklist remains useful, but
use the guide's current verification command and expected test count; record
actual results in [ENVIRONMENT.md](../../../../inventory-service/ENVIRONMENT.md). Do not regenerate the supplied wrapper.

## Materials

- [Inventory service scaffold](resources/01-Inventory-service-scaffold.txt) — Earlier standalone scaffold and Ubuntu Bash commands; use the canonical setup above for this checkout.
- [Clean-build check](resources/02-Clean-build-check.txt) — Keep a short, observable check alongside the environment record.
- [Official build references](resources/03-Official-build-references.txt) — Identify the authoritative documentation behind the selected project layout and build configuration.

## Check your understanding

The project can be built from a recorded, repeatable setup.

## Next lesson

Next, use that setup to implement the inventory business rules.
