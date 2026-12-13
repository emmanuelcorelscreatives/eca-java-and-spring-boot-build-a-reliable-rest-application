# 11. Configuration profiles

[Course index](../../../../README.md)

## Learning objective

Separate local, test, and deployment settings without changing application code.

## Runnable continuation

Use the [canonical app setup and run guide](../../../../inventory-service/README.md#setup-no-services-or-paid-resources-required)'s profile comparison from `inventory-service/`
within the checkout and record observations in [ENVIRONMENT.md](../../../../inventory-service/ENVIRONMENT.md).
Compare the actual [local](../../../../inventory-service/src/main/resources/application-local.properties),
[test](../../../../inventory-service/src/main/resources/application-test.properties), and
[deploy](../../../../inventory-service/src/main/resources/application-deploy.properties) settings:
8081, 8082 and 8090 respectively; the default uses a random loopback port.
The older profile example below remains illustrative, not a file set to paste
over these settings. Use the guide's packaged-jar launch and POSIX/Windows
build commands, stop each own process, and override with port 0 when needed.
The `deploy` name is not a deployment or security guarantee.

## Materials

- [Configuration profile example and run notes](resources/01-Configuration-profile-example-and-run-notes.txt) — Copyable non-secret property values, launch commands, and observations to check.

## Check your understanding

The same application can select documented settings for different environments.

## Next lesson

Next, assemble the inventory and reservation endpoints.
