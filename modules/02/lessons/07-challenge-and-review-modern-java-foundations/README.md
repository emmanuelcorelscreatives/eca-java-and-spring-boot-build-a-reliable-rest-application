# 7. Challenge and review: Modern Java foundations

[Course index](../../../../README.md)

## Learning objective

Verify and, if needed, correct inventory-rule behavior for empty, invalid, and boundary inputs.

## Runnable continuation

Use the [canonical app setup and run guide](../../../../inventory-service/README.md#setup-no-services-or-paid-resources-required) and [exercises and solutions](../../../../inventory-service/docs/exercises.md) for the current immutable rule API.
From the checkout root, `cd inventory-service`; after the documented build,
run `java -cp target/classes com.example.inventory.InventoryRuleChallenge`.
The expected reference summary is seven passed checks, not an observation of
your run. The older runner and compile commands below belong to a different
rule-constructor example; do not paste them over the current implementation.
Keep the worksheet and independent challenge, recording your own results.
The setup guide retains POSIX and Windows wrapper correspondence.

## Materials

- [Inventory rule challenge runner](resources/01-Inventory-rule-challenge-runner.txt) — Provides a runnable Java review harness for the required empty, invalid, boundary, and unchanged-state cases.
- [Stage 1 rule review commands](resources/02-Stage-1-rule-review-commands.txt) — Commands for the earlier runner; use the current run guide above for this checkout.
- [Expected-versus-observed review worksheet](resources/03-Expected-versus-observed-review-worksheet.txt) — Retains the challenge inputs, first observations, final observations, correction reasons, and evidence limits.
- [Seventy-minute independent challenge](resources/04-Seventy-minute-independent-challenge.txt) — Guides independent verification and correction of the learner's runnable Stage 1 Java rules.

## Check your understanding

The Java rules have evidence for empty, invalid, and boundary cases.

## Next lesson

Next, connect the rules to Spring components through dependency injection.
