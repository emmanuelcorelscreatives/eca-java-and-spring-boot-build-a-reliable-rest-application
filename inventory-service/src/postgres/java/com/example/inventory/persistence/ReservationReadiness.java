package com.example.inventory.persistence;

import javax.sql.DataSource;
import org.springframework.boot.health.contributor.Health;
import org.springframework.boot.health.contributor.HealthIndicator;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

/** Opt-in read-only admission signal. Never returns addresses, causes or details. */
@Component("reservationReadiness")
@Profile("postgres & readiness")
public class ReservationReadiness implements HealthIndicator {
    private final DataSource dataSource;
    private final LocalAvailability dependency;

    public ReservationReadiness(DataSource dataSource, LocalAvailability dependency) {
        this.dataSource = dataSource;
        this.dependency = dependency;
    }

    @Override
    public Health health() {
        try (var connection = dataSource.getConnection();
             var statement = connection.createStatement()) {
            statement.setQueryTimeout(1);
            try (var row = statement.executeQuery("SELECT 1")) {
                if (!row.next() || row.getInt(1) != 1) return Health.down().build();
            }
            // Same optional/200ms/no-redirect loopback contract as reservations.
            dependency.check();
            return Health.up().build();
        } catch (Exception unavailable) {
            // No exception attachment: even authenticated health output stays minimal.
            return Health.down().build();
        }
    }
}
