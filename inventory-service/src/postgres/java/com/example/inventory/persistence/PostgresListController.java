package com.example.inventory.persistence;

import java.util.List;
import com.example.inventory.StockItem;
import org.springframework.context.annotation.Profile;
import org.springframework.web.bind.annotation.*;

/** Additive lesson 15 bounded projection; existing item/reservation routes are unchanged. */
@RestController
@Profile("postgres")
public class PostgresListController {
    private final PostgresInventoryService service;
    public PostgresListController(PostgresInventoryService service) { this.service = service; }
    @GetMapping("/api/inventory")
    public List<StockItem> inventory() { return service.firstTwenty(); }
}
