package com.example.inventory;

import java.util.Map;

public final class InventoryRules {
    public ReservationDecision reserve(
            Map<String, StockItem> stockBySku,
            ReservationIntent intent) {
        StockItem stock = stockBySku.get(intent.sku());
        if (stock == null) {
            throw new InventoryRuleException(
                    InventoryRuleException.Reason.UNKNOWN_SKU,
                    "No stock item for " + intent.sku());
        }
        if (stock.available() < intent.quantity()) {
            throw new InventoryRuleException(
                    InventoryRuleException.Reason.INSUFFICIENT_STOCK,
                    "Not enough stock for " + intent.sku());
        }

        StockItem updated = new StockItem(
                stock.sku(), stock.available() - intent.quantity());
        return new ReservationDecision(updated, intent.quantity());
    }
}
