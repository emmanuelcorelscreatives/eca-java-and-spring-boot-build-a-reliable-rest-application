package com.example.inventory.persistence;

import java.io.IOException;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Profile;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/** Fixed-field, synchronous trace for the canonical reservation POST only. */
@Component
@Profile("postgres & correlation")
@Order(Ordered.HIGHEST_PRECEDENCE + 20)
public final class ReservationTrace extends OncePerRequestFilter {
    private static final org.slf4j.Logger LOG = LoggerFactory.getLogger(ReservationTrace.class);
    private static final ThreadLocal<Scope> CURRENT = new ThreadLocal<>();
    private enum Symptom { NONE, TIMEOUT, UNAVAILABLE }
    private static final class Scope { Symptom symptom = Symptom.NONE; }

    static void dependencyFailure(ReliabilityFailure failure) {
        var scope = CURRENT.get();
        if (scope == null) return;
        if ("DEPENDENCY_TIMEOUT".equals(failure.code)) scope.symptom = Symptom.TIMEOUT;
        if ("DEPENDENCY_UNAVAILABLE".equals(failure.code)) scope.symptom = Symptom.UNAVAILABLE;
    }

    @Override protected boolean shouldNotFilter(HttpServletRequest request) {
        return !"POST".equals(request.getMethod())
                || !(request.getContextPath() + "/api/reservations").equals(request.getRequestURI());
    }

    @Override protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                             FilterChain chain) throws ServletException, IOException {
        String id = UUID.randomUUID().toString();
        var scope = new Scope();
        long start = System.nanoTime();
        CURRENT.set(scope);
        boolean completed = false;
        try {
            response.setHeader("X-Request-Id", id);
            chain.doFilter(request, response);
            completed = true;
        } finally {
            CURRENT.remove();
            // Fixed schema. Never include request-derived strings, exception text or values.
            long elapsed = TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - start);
            LOG.info("reservation_request request_id={} route=reservation_create status={} dependency={} elapsed_ms={}",
                    id, completed ? response.getStatus() : 500, scope.symptom, elapsed);
        }
    }
}
