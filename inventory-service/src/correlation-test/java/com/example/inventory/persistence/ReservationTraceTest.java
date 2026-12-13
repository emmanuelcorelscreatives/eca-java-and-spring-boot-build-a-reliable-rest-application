package com.example.inventory.persistence;

import java.nio.charset.StandardCharsets;
import java.util.UUID;
import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.read.ListAppender;
import jakarta.servlet.ServletException;
import org.junit.jupiter.api.Test;
import org.slf4j.LoggerFactory;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import static org.junit.jupiter.api.Assertions.*;

class ReservationTraceTest {
    @Test void distinctTokensFixedFieldsAndCleanupOnFailure() throws Exception {
        var logger = (Logger) LoggerFactory.getLogger(ReservationTrace.class);
        var events = new ListAppender<ILoggingEvent>();
        events.start();
        logger.addAppender(events);
        try {
            var filter = new ReservationTrace();
            var first = new MockHttpServletResponse();
            assertThrows(ServletException.class, () -> filter.doFilter(request(), first, (req, res) -> {
                ReservationTrace.dependencyFailure(new ReliabilityFailure("DEPENDENCY_TIMEOUT", 504));
                throw new ServletException("private-exception-marker");
            }));
            // Must not attach to any request after escaping the filter.
            var scope = ReservationTrace.class.getDeclaredField("CURRENT");
            scope.setAccessible(true);
            assertNull(((ThreadLocal<?>) scope.get(null)).get(), "worker thread scope must be cleared");
            ReservationTrace.dependencyFailure(new ReliabilityFailure("DEPENDENCY_UNAVAILABLE", 503));
            var second = new MockHttpServletResponse();
            filter.doFilter(request(), second, (req, res) -> second.setStatus(201));
            var firstId = first.getHeader("X-Request-Id");
            var secondId = second.getHeader("X-Request-Id");
            assertNotEquals(UUID.fromString(firstId), UUID.fromString(secondId));
            assertEquals(2, events.list.size());
            var one = events.list.get(0).getFormattedMessage();
            var two = events.list.get(1).getFormattedMessage();
            assertTrue(one.matches("reservation_request request_id=" + firstId + " route=reservation_create status=500 dependency=TIMEOUT elapsed_ms=[0-9]+"));
            assertTrue(two.matches("reservation_request request_id=" + secondId + " route=reservation_create status=201 dependency=NONE elapsed_ms=[0-9]+"));
            assertFalse((one + two).contains("marker"));
            assertTrue(events.list.stream().allMatch(event -> event.getThrowableProxy() == null));
            var outside = new MockHttpServletResponse();
            filter.doFilter(new MockHttpServletRequest("GET", "/actuator/health"), outside, (req, res) -> {});
            assertNull(outside.getHeader("X-Request-Id"));
            assertEquals(2, events.list.size());
        } finally {
            logger.detachAppender(events);
            events.stop();
        }
    }

    private MockHttpServletRequest request() {
        var request = new MockHttpServletRequest("POST", "/api/reservations");
        request.setQueryString("private-query-marker");
        request.addHeader("Authorization", "private-credential-marker");
        request.addHeader("X-Request-Id", "inbound-id-marker");
        request.addHeader("Idempotency-Key", "private-key-marker");
        request.setContent("private-body-marker".getBytes(StandardCharsets.UTF_8));
        return request;
    }
}
