package com.example.inventory.persistence;

import java.time.Instant;
import jakarta.persistence.*;

@Entity
@Table(name = "audit_event")
public class AuditEventEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY) Long id;
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "reservation_id", nullable = false) ReservationEntity reservation;
    @Column(name = "event_type", nullable = false, length = 64) String eventType;
    @Column(name = "created_at", nullable = false) Instant createdAt;
    protected AuditEventEntity() {}
    AuditEventEntity(ReservationEntity reservation) {
        this.reservation = reservation; this.eventType = "CREATED"; this.createdAt = Instant.now();
    }
}
