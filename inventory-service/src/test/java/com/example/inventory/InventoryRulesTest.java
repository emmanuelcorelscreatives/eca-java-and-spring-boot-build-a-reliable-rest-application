package com.example.inventory;

import java.util.Map;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class InventoryRulesTest {
    private final InventoryRules rules = new InventoryRules();
    private final Map<String, StockItem> stock = Map.of("PEN-01", new StockItem("PEN-01", 8));

    @Test void subtractionDoesNotMutateSource() {
        var result = rules.reserve(stock, new ReservationIntent("PEN-01", 3));
        assertEquals(5, result.updatedStock().available());
        assertEquals(3, result.reservedQuantity());
        assertEquals(8, stock.get("PEN-01").available());
    }
    @Test void exactStockLeavesZero() {
        assertEquals(0, rules.reserve(stock, new ReservationIntent("PEN-01", 8))
                .updatedStock().available());
    }
    @Test void minimumLeavesSeven() {
        assertEquals(7, rules.reserve(stock, new ReservationIntent("PEN-01", 1))
                .updatedStock().available());
    }
    @Test void shortageDoesNotMutateSource() {
        var error = assertThrows(InventoryRuleException.class,
                () -> rules.reserve(stock, new ReservationIntent("PEN-01", 9)));
        assertEquals(InventoryRuleException.Reason.INSUFFICIENT_STOCK, error.reason());
        assertEquals(8, stock.get("PEN-01").available());
    }
    @Test void emptyAndUnknownFail() {
        for (var map : java.util.List.of(stock, Map.<String, StockItem>of())) {
            assertEquals(InventoryRuleException.Reason.UNKNOWN_SKU,
                    assertThrows(InventoryRuleException.class,
                        () -> rules.reserve(map, new ReservationIntent("MUG-02", 1))).reason());
        }
    }
    @Test void invalidInputsFailBeforeDecision() {
        assertThrows(IllegalArgumentException.class, () -> new ReservationIntent("PEN-01", 0));
        assertThrows(IllegalArgumentException.class, () -> new ReservationIntent("PEN-01", -1));
        assertThrows(IllegalArgumentException.class, () -> new ReservationIntent(" ", 1));
        assertThrows(IllegalArgumentException.class, () -> new ReservationIntent(null, 1));
        assertThrows(IllegalArgumentException.class, () -> new StockItem("PEN-01", -1));
        assertThrows(IllegalArgumentException.class, () -> new StockItem(null, 0));
    }
}
