package com.example.inventory;

import java.util.HashMap;
import java.util.Map;
import java.util.NoSuchElementException;
import org.springframework.stereotype.Service;

/** Single-process Stage 2 adapter. Restart loses all state; not a persistence solution. */
@Service
@org.springframework.context.annotation.Profile("!postgres")
public class InventoryService implements InventoryOperations {
    private final Map<String, StockItem> stock = new HashMap<>(
            Map.of("PEN-01", new StockItem("PEN-01", 10)));
    private final Map<Long, Reservation> reservations = new HashMap<>();
    private final InventoryRules rules;
    private long nextId;

    public InventoryService() {
        this(new InventoryRules());
    }

    // Explicit injection point for focused framework-free service tests.
    InventoryService(InventoryRules rules) {
        this.rules = rules;
    }

    public synchronized StockItem item(String sku) {
        StockItem item = stock.get(sku);
        if (item == null) {
            throw new NoSuchElementException("item not found");
        }
        return item;
    }

    public synchronized Reservation reserve(ReservationRequest request) {
        // Reuse Stage 1's pure decision: invalid/unknown/shortage cannot mutate stock.
        ReservationDecision decision = rules.reserve(stock,
                new ReservationIntent(request.sku(), request.quantity()));
        Reservation result = new Reservation(++nextId, request.sku(), request.quantity());
        stock.put(request.sku(), decision.updatedStock());
        reservations.put(result.id(), result);
        return result;
    }

    public synchronized Reservation reservation(long id) {
        Reservation result = reservations.get(id);
        if (result == null) {
            throw new NoSuchElementException("reservation not found");
        }
        return result;
    }
}
