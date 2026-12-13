package com.example.inventory;

public final class InventoryRuleException extends RuntimeException {
    public enum Reason {
        UNKNOWN_SKU,
        INSUFFICIENT_STOCK
    }

    private final Reason reason;

    public InventoryRuleException(Reason reason, String message) {
        super(message);
        this.reason = reason;
    }

    public Reason reason() {
        return reason;
    }
}
