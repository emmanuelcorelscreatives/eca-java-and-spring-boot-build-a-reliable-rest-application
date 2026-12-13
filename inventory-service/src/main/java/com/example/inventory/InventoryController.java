package com.example.inventory;

import java.net.URI;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api")
public class InventoryController {
    private final InventoryOperations service;

    public InventoryController(InventoryOperations service) {
        this.service = service;
    }

    @GetMapping("/inventory/{sku}")
    public StockItem item(@PathVariable String sku) {
        return service.item(sku);
    }

    @PostMapping("/reservations")
    public ResponseEntity<Reservation> reserve(@Valid @RequestBody ReservationRequest request,
            @RequestHeader(value = "Idempotency-Key", required = false) String key) {
        Reservation result = service.reserve(request, key);
        return ResponseEntity.created(URI.create("/api/reservations/" + result.id())).body(result);
    }

    @GetMapping("/reservations/{id}")
    public Reservation reservation(@PathVariable long id) {
        return service.reservation(id);
    }
}
