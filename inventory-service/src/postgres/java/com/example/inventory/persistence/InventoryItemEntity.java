package com.example.inventory.persistence;

import jakarta.persistence.*;

@Entity
@Table(name = "inventory_item")
public class InventoryItemEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) Long id;
    @Column(nullable = false, unique = true, length = 64) String sku;
    @Column(name = "available_quantity", nullable = false) int available;
    @Version @Column(nullable = false) long version;
    protected InventoryItemEntity() {}
    public String sku() { return sku; }
    public InventoryItemEntity(String sku, int available) { this.sku = sku; this.available = available; }
}
