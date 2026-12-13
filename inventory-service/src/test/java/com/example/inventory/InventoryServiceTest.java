package com.example.inventory;

import java.util.ArrayList;
import java.util.concurrent.*;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import static org.junit.jupiter.api.Assertions.*;

class InventoryServiceTest {
    @Test void consecutiveReservationsUseUpdatedStock() {
        var service = new InventoryService(new InventoryRules());
        var first = service.reserve(new ReservationRequest("PEN-01", 3));
        var second = service.reserve(new ReservationRequest("PEN-01", 7));
        assertEquals(0, service.item("PEN-01").available());
        assertNotEquals(first.id(), second.id());
        assertEquals(first, service.reservation(first.id()));
        assertThrows(InventoryRuleException.class,
                () -> service.reserve(new ReservationRequest("PEN-01", 1)));
        assertEquals(0, service.item("PEN-01").available());
    }

    @Test @Timeout(10) void oneProcessCannotOversell() throws Exception {
        var service = new InventoryService(new InventoryRules());
        var start = new CountDownLatch(1);
        try (var pool = Executors.newFixedThreadPool(4)) {
            var futures = new ArrayList<Future<Boolean>>();
            for (int i = 0; i < 20; i++) {
                futures.add(pool.submit(() -> {
                    assertTrue(start.await(2, TimeUnit.SECONDS));
                    try {
                        service.reserve(new ReservationRequest("PEN-01", 1));
                        return true;
                    } catch (InventoryRuleException e) {
                        assertEquals(InventoryRuleException.Reason.INSUFFICIENT_STOCK, e.reason());
                        return false;
                    }
                }));
            }
            start.countDown();
            int accepted = 0;
            for (var future : futures) {
                if (future.get(3, TimeUnit.SECONDS)) accepted++;
            }
            assertEquals(10, accepted);
            assertEquals(0, service.item("PEN-01").available());
        }
    }
}
