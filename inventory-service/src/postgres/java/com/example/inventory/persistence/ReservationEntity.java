package com.example.inventory.persistence;

import java.time.Instant;
import jakarta.persistence.*;

@Entity
@Table(name = "reservation")
public class ReservationEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) Long id;
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "inventory_item_id", nullable = false) InventoryItemEntity item;
    @Column(name = "customer_id", nullable = false, length = 128) String customerId;
    @Column(name = "requested_quantity", nullable = false) int quantity;
    @Column(name = "created_at", nullable = false) Instant createdAt;
    protected ReservationEntity() {}
    ReservationEntity(InventoryItemEntity item, int quantity, String customer) {
        this.item = item; this.quantity = quantity;
        // Identity is chosen by the trusted service, never from request JSON.
        this.customerId = customer; this.createdAt = Instant.now();
    }
}
