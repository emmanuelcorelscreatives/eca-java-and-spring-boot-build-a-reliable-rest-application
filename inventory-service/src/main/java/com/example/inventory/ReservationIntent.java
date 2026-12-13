package com.example.inventory;

public record ReservationIntent(String sku, int quantity) {
    public ReservationIntent {
        if (sku == null || sku.isBlank()) {
            throw new IllegalArgumentException("sku required");
        }
        if (quantity <= 0) {
            throw new IllegalArgumentException("quantity must be positive");
        }
    }
}
