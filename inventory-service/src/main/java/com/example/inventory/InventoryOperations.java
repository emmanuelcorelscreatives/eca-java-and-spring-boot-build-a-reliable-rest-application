package com.example.inventory;

/** Stable application boundary shared by the map and opt-in database adapters. */
public interface InventoryOperations {
    StockItem item(String sku);
    Reservation reserve(ReservationRequest request);
    Reservation reservation(long id);
    default Reservation reserve(ReservationRequest request, String key) {
        if (key != null) throw new IllegalArgumentException("Request keys require the PostgreSQL adapter");
        return reserve(request);
    }
}
