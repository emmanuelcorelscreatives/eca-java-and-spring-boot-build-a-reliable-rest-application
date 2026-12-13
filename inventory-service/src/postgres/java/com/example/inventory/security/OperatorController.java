package com.example.inventory.security;

import java.util.List;
import com.example.inventory.StockItem;
import com.example.inventory.persistence.PostgresInventoryService;
import org.springframework.context.annotation.Profile;
import org.springframework.web.bind.annotation.*;

@RestController
@Profile("secured & postgres")
public class OperatorController {
    private final PostgresInventoryService service;
    public OperatorController(PostgresInventoryService service) { this.service = service; }
    @GetMapping("/api/operator/inventory")
    List<StockItem> inventory() { return service.firstTwenty(); }
}
