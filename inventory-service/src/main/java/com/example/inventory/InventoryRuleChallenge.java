package com.example.inventory;

import java.util.Map;

/** Stage 1 command-line checks for the same pure rules used by the HTTP service. */
public final class InventoryRuleChallenge {
    private static int passed;
    private static final InventoryRules RULES = new InventoryRules();
    private static final Map<String, StockItem> FIVE = Map.of("SKU-RED", new StockItem("SKU-RED", 5));

    public static void main(String[] args) {
        rejects("empty", InventoryRuleException.Reason.UNKNOWN_SKU, Map.of(), 1);
        invalid(-1);
        invalid(0);
        remaining(1, 4);
        remaining(5, 0);
        rejects("shortage", InventoryRuleException.Reason.INSUFFICIENT_STOCK, FIVE, 6);
        check("failed decision leaves source unchanged", FIVE.get("SKU-RED").available() == 5);
        System.out.println("Summary: " + passed + " passed, 0 failed");
    }
    private static void invalid(int quantity) {
        try {
            new ReservationIntent("SKU-RED", quantity);
        } catch (IllegalArgumentException expected) {
            check("invalid quantity " + quantity, true);
            return;
        }
        throw new AssertionError("invalid quantity accepted: " + quantity);
    }
    private static void remaining(int quantity, int expected) {
        check("reserve " + quantity, RULES.reserve(FIVE,
                new ReservationIntent("SKU-RED", quantity)).updatedStock().available() == expected);
    }
    private static void rejects(String label, InventoryRuleException.Reason reason,
                                 Map<String, StockItem> stock, int quantity) {
        try {
            RULES.reserve(stock, new ReservationIntent("SKU-RED", quantity));
        } catch (InventoryRuleException error) {
            check(label, error.reason() == reason);
            return;
        }
        throw new AssertionError(label + " accepted");
    }
    private static void check(String label, boolean ok) {
        if (!ok) throw new AssertionError(label);
        passed++;
        System.out.println("PASS | " + label);
    }
}
