package com.example.inventory.persistence;

import java.sql.SQLException;
import org.junit.jupiter.api.Test;
import org.springframework.orm.ObjectOptimisticLockingFailureException;
import static org.junit.jupiter.api.Assertions.*;

class RetryPolicyTest {
    @Test void retriesOnlyKnownRollbackCases() {
        assertTrue(RetryPolicy.knownRollback(new ObjectOptimisticLockingFailureException("Inventory", 1L)));
        for (String state : new String[]{"40001", "40P01"})
            assertTrue(RetryPolicy.knownRollback(new IllegalStateException(new SQLException("test", state))));
        for (String state : new String[]{"08006", "23505", "55P03", "P2025"})
            assertFalse(RetryPolicy.knownRollback(new IllegalStateException(new SQLException("test", state))));
        assertFalse(RetryPolicy.knownRollback(new ReliabilityFailure("DEPENDENCY_TIMEOUT", 504)));
    }
}
