package com.example.inventory;

public record StockItem(String sku, int available) {
    public StockItem {
        if (sku == null || sku.isBlank()) {
            throw new IllegalArgumentException("sku required");
        }
        if (available < 0) {
            throw new IllegalArgumentException("available must be nonnegative");
        }
    }
}
