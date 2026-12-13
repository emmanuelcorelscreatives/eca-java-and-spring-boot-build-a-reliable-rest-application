package com.example.inventory.persistence;

import java.sql.SQLException;
import org.springframework.orm.ObjectOptimisticLockingFailureException;

final class RetryPolicy {
    private RetryPolicy() {}
    static boolean hasSqlState(Throwable error, String state) {
        for (Throwable cause = error; cause != null; cause = cause.getCause()) {
            if (cause instanceof SQLException sql && state.equals(sql.getSQLState())) return true;
        }
        return false;
    }
    static boolean knownRollback(Throwable error) {
        // All three cases prove this transaction did not commit. Do not retry 08xxx,
        // unknown SQL states, downstream failures, integrity faults or arbitrary 5xx.
        for (Throwable cause = error; cause != null; cause = cause.getCause()) {
            if (cause instanceof ObjectOptimisticLockingFailureException) return true;
            if (cause instanceof SQLException sql)
                return "40001".equals(sql.getSQLState()) || "40P01".equals(sql.getSQLState());
        }
        return false;
    }
}
