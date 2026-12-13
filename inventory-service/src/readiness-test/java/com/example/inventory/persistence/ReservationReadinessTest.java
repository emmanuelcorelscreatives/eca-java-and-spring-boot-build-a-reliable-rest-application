package com.example.inventory.persistence;

import java.sql.*;
import javax.sql.DataSource;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ReservationReadinessTest {
    @Test void checksReadOnlyQueryAndOptionalDependencyWithoutDetails() throws Exception {
        var source = mock(DataSource.class);
        var connection = mock(Connection.class);
        var statement = mock(Statement.class);
        var row = mock(ResultSet.class);
        when(source.getConnection()).thenReturn(connection);
        when(connection.createStatement()).thenReturn(statement);
        when(statement.executeQuery("SELECT 1")).thenReturn(row);
        when(row.next()).thenReturn(true);
        when(row.getInt(1)).thenReturn(1);
        var health = new ReservationReadiness(source, new LocalAvailability("")).health();
        assertEquals("UP", health.getStatus().getCode());
        assertTrue(health.getDetails().isEmpty());
        verify(statement).setQueryTimeout(1);
        verify(connection).close();
        verify(statement).close();
    }
    @Test void failedConnectionIsDownWithoutExceptionText() throws Exception {
        var source = mock(DataSource.class);
        when(source.getConnection()).thenThrow(new SQLException("private-internal-marker"));
        var health = new ReservationReadiness(source, new LocalAvailability("")).health();
        assertEquals("DOWN", health.getStatus().getCode());
        assertTrue(health.getDetails().isEmpty());
        assertFalse(health.toString().contains("private-internal-marker"));
    }
}
