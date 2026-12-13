package com.example.inventory;

import java.util.Map;

public final class InventoryExample {
    public static void main(String[] args) {
        Map<String, StockItem> startingStock = Map.of(
                "PEN-01", new StockItem("PEN-01", 8));
        InventoryRules rules = new InventoryRules();

        ReservationDecision first = rules.reserve(
                startingStock, new ReservationIntent("PEN-01", 3));
        System.out.println("First: reserved=" + first.reservedQuantity()
                + ", remaining=" + first.updatedStock().available());
        System.out.println("Source stock: "
                + startingStock.get("PEN-01").available());

        Map<String, StockItem> afterFirst = Map.of(
                "PEN-01", first.updatedStock());
        ReservationDecision second = rules.reserve(
                afterFirst, new ReservationIntent("PEN-01", 4));
        System.out.println("Second: reserved=" + second.reservedQuantity()
                + ", remaining=" + second.updatedStock().available());

        Map<String, StockItem> afterSecond = Map.of(
                "PEN-01", second.updatedStock());
        showFailure(rules, afterSecond, new ReservationIntent("PEN-01", 2));
        showFailure(rules, afterSecond, new ReservationIntent("MUG-02", 1));
    }

    private static void showFailure(
            InventoryRules rules,
            Map<String, StockItem> stockBySku,
            ReservationIntent intent) {
        try {
            ReservationDecision decision = rules.reserve(stockBySku, intent);
            System.out.println("Unexpected acceptance: " + decision);
        } catch (InventoryRuleException e) {
            System.out.println("Rejected: " + e.reason());
        }
    }
}
