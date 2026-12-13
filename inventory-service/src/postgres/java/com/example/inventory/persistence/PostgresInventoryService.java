package com.example.inventory.persistence;

import java.util.*;
import com.example.inventory.*;
import org.springframework.context.annotation.Profile;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.beans.factory.annotation.Value;

@Service
@Profile("postgres")
public class PostgresInventoryService implements InventoryOperations {
    private final InventoryJpaRepository items;
    private final ReservationJpaRepository reservations;
    private final AuditJpaRepository audits;
    private static final org.slf4j.Logger LOG = org.slf4j.LoggerFactory.getLogger(PostgresInventoryService.class);
    private final TransactionTemplate transaction;
    private final JdbcTemplate jdbc;
    private final LocalAvailability dependency;
    private final com.example.inventory.security.CallerIdentity caller;
    private final String lockMode;
    private final int lockTimeoutMillis;
    private final InventoryRules rules = new InventoryRules();

    public PostgresInventoryService(InventoryJpaRepository items,
            ReservationJpaRepository reservations, AuditJpaRepository audits,
            PlatformTransactionManager manager, JdbcTemplate jdbc, LocalAvailability dependency,
            com.example.inventory.security.CallerIdentity caller,
            @Value("${inventory.lock-mode:optimistic}") String lockMode,
            @Value("${inventory.lock-timeout-ms:750}") int lockTimeoutMillis) {
        this.caller = caller;
        this.items = items; this.reservations = reservations; this.audits = audits;
        this.transaction = new TransactionTemplate(manager);
        this.transaction.setTimeout(5);
        this.transaction.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        this.transaction.setIsolationLevel(TransactionDefinition.ISOLATION_READ_COMMITTED);
        if (lockTimeoutMillis < 100 || lockTimeoutMillis > 3000)
            throw new IllegalArgumentException("Lock timeout must be 100..3000 ms");
        this.lockTimeoutMillis = lockTimeoutMillis;
        this.jdbc = jdbc; this.dependency = dependency; this.lockMode = lockMode;
        if (!Set.of("optimistic", "pessimistic").contains(lockMode))
            throw new IllegalArgumentException("Unknown lock mode");
    }
    @Transactional(readOnly = true)
    public StockItem item(String sku) {
        return stock(requireItem(sku));
    }
    private InventoryItemEntity requireItem(String sku) {
        return items.findBySku(sku).orElseThrow(() -> new NoSuchElementException("item not found"));
    }
    private StockItem stock(InventoryItemEntity item) { return new StockItem(item.sku, item.available); }
    public Reservation reserve(ReservationRequest request) { return reserve(request, null); }

    public Reservation reserve(ReservationRequest request, String key) {
        String customer = caller.customer();
        if (key != null && !key.matches("[A-Za-z0-9._:-]{1,80}"))
            throw new IllegalArgumentException("Invalid request key");
        // TransactionTemplate returns only AFTER commit. Never retry ambiguous connection loss.
        for (int attempt = 1; attempt <= 3; attempt++) {
            try {
                return transaction.execute(status -> reserveOnce(request, key, customer));
            } catch (RuntimeException error) {
                if (RetryPolicy.hasSqlState(error, "55P03"))
                    throw new ReliabilityFailure("LOCK_TIMEOUT", 503);
                if (!RetryPolicy.knownRollback(error)) throw error;
                LOG.info("Reservation transaction rolled back: lock_mode={} attempt={} retry={}",
                        lockMode, attempt, attempt < 3);
                if (attempt == 3) throw new ReliabilityFailure("RETRY_EXHAUSTED", 503);
                try { Thread.sleep(25L * attempt); }
                catch (InterruptedException interrupted) {
                    Thread.currentThread().interrupt();
                    throw new ReliabilityFailure("RETRY_INTERRUPTED", 503);
                }
            }
        }
        throw new IllegalStateException("Unreachable retry state");
    }

    private Reservation reserveOnce(ReservationRequest request, String key, String customer) {
        jdbc.execute("SET LOCAL lock_timeout = '" + lockTimeoutMillis + "ms'");
        jdbc.execute("SET LOCAL statement_timeout = '2000ms'");
        if (key != null) {
            jdbc.update("INSERT INTO reservation_request(customer_id, request_key, sku, quantity) VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING",
                    customer, key, request.sku(), request.quantity());
            var rows = jdbc.queryForList("SELECT sku, quantity, reservation_id FROM reservation_request WHERE customer_id = ? AND request_key = ? FOR UPDATE", customer, key);
            var row = rows.getFirst();
            if (!request.sku().equals(row.get("sku")) || request.quantity() != ((Number) row.get("quantity")).intValue())
                throw new ReliabilityFailure("IDEMPOTENCY_CONFLICT", 409);
            if (row.get("reservation_id") != null)
                return transfer(reservations.findById(((Number) row.get("reservation_id")).longValue()).orElseThrow());
        }
        // A bounded, read-only local check; replay of a committed request bypasses it.
        try {
            dependency.check();
        } catch (ReliabilityFailure failure) {
            ReservationTrace.dependencyFailure(failure);
            throw failure;
        }
        InventoryItemEntity item = (lockMode.equals("pessimistic") ? items.findLockedBySku(request.sku())
                : items.findBySku(request.sku())).orElseThrow(() -> new NoSuchElementException("item not found"));
        var decision = rules.reserve(Map.of(item.sku, stock(item)),
                new ReservationIntent(request.sku(), request.quantity()));
        item.available = decision.updatedStock().available();
        // A flush sends SQL but does not commit; a later insert failure must undo this.
        items.saveAndFlush(item);
        ReservationEntity reservation = reservations.saveAndFlush(new ReservationEntity(item, request.quantity(), customer));
        audits.saveAndFlush(new AuditEventEntity(reservation));
        if (key != null) jdbc.update("UPDATE reservation_request SET reservation_id = ? WHERE customer_id = ? AND request_key = ?", reservation.id, customer, key);
        return transfer(reservation);
    }
    @Transactional(readOnly = true)
    public Reservation reservation(long id) {
        var row = reservations.findById(id).orElseThrow(() -> new NoSuchElementException("reservation not found"));
        caller.requireOwner(row.customerId);
        return transfer(row);
    }
    private Reservation transfer(ReservationEntity row) {
        return new Reservation(row.id, row.item.sku(), row.quantity);
    }
    @Transactional(readOnly = true)
    public List<StockItem> firstTwenty() { return items.boundedRows(PageRequest.of(0, 20)); }
}
