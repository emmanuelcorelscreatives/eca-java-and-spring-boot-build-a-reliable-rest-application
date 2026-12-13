package com.example.inventory.persistence;

import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.util.Properties;
import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import static org.junit.jupiter.api.Assertions.*;

/** Prior database: real Flyway V1, data, then V2 using the same migration resources. */
@EnabledIfEnvironmentVariable(named = "INVENTORY_PG_VERIFY", matches = "private-socket")
@Timeout(45)
class PostgresMigrationTest {
    @Test void upgradePreservesV1RowsAndIsRepeatable() throws Exception {
        var socket = Path.of(System.getenv("INVENTORY_PG_SOCKET"));
        assertTrue(socket.isAbsolute() && socket.getFileName().toString().equals(".s.PGSQL.5432"));
        assertTrue(Files.exists(socket));
        var props = new Properties();
        props.setProperty("user", "learner");
        props.setProperty("socketFactory", "org.newsclub.net.unix.AFUNIXSocketFactory$FactoryArg");
        props.setProperty("socketFactoryArg", socket.toString());
        props.setProperty("sslmode", "disable");
        props.setProperty("gssEncMode", "disable");
        props.setProperty("connectTimeout", "5");
        props.setProperty("socketTimeout", "8");
        String database = System.getenv().getOrDefault("INVENTORY_TEST_PRIOR_DB", "inventory_prior");
        assertTrue(database.matches("[a-z][a-z0-9_]{0,62}"));
        var url = "jdbc:postgresql://localhost/" + database;
        var dataSource = new org.postgresql.ds.PGSimpleDataSource();
        dataSource.setURL(url);
        for (String key : props.stringPropertyNames()) {
            if (key.equals("user")) dataSource.setUser(props.getProperty(key));
            else dataSource.setProperty(key, props.getProperty(key));
        }
        var v1 = Flyway.configure().dataSource(dataSource).target("1").cleanDisabled(true).load();
        var v2 = Flyway.configure().dataSource(dataSource).target("2").cleanDisabled(true).load();
        var v3 = Flyway.configure().dataSource(dataSource).target("3").cleanDisabled(true).load();
        var latest = Flyway.configure().dataSource(dataSource).cleanDisabled(true).load();
        try (var conn = DriverManager.getConnection(url, props)) {
            assertEquals("true", value(conn, "SELECT (inet_server_addr() IS NULL)::text"));
            assertEquals("", value(conn, "SHOW listen_addresses"));
            assertEquals("true", value(conn, "SELECT (to_regclass('flyway_schema_history') IS NULL)::text"));
            assertEquals(1, v1.migrate().migrationsExecuted);
            assertEquals("1", history(conn));
            assertEquals("true", value(conn, "SELECT (to_regclass('audit_event') IS NULL)::text"));
            try (var statement = conn.createStatement()) {
                statement.execute(Files.readString(Path.of("scripts/postgres/prior-fixture.sql")));
            }
            assertEquals(1, v2.migrate().migrationsExecuted);
            assertEquals("1,2", history(conn));
            assertEquals("true", value(conn, "SELECT (to_regclass('reservation_request') IS NULL)::text"));
            assertEquals(1, v3.migrate().migrationsExecuted);
            assertEquals("1,2,3", history(conn));
            try (var statement = conn.createStatement()) {
                statement.execute("INSERT INTO reservation_request(request_key, sku, quantity, reservation_id) SELECT 'legacy-key', 'PEN-01', 2, id FROM reservation");
            }
            assertEquals(1, latest.migrate().migrationsExecuted);
            assertEquals("local-learner:legacy-key:1", value(conn,
                    "SELECT customer_id || ':' || request_key || ':' || reservation_id FROM reservation_request"));
            assertEquals("1", value(conn, "SELECT count(*) FROM reservation_request"));
            assertEquals("1,2,3,4", history(conn));
            assertEquals("8:1:2:prior-fixture", value(conn, """
                    SELECT i.available_quantity || ':' || i.version || ':' || r.requested_quantity || ':' || r.customer_id
                    FROM inventory_item i JOIN reservation r ON r.inventory_item_id = i.id
                    WHERE i.sku = 'PEN-01'
                    """));
            assertEquals("0", value(conn, "SELECT count(*) FROM audit_event"));
            assertEquals(0, latest.migrate().migrationsExecuted);
            latest.validate();
            System.out.println("PASS: real V1 -> V2 -> V3 -> V4; legacy key preserved; prior row 8:1:2; no fabricated audit; rerun applied 0");
        }
    }
    private String history(Connection conn) throws Exception {
        return value(conn, "SELECT string_agg(version, ',' ORDER BY installed_rank) FROM flyway_schema_history WHERE success");
    }
    private String value(Connection conn, String sql) throws Exception {
        try (var stmt = conn.createStatement(); var rows = stmt.executeQuery(sql)) {
            assertTrue(rows.next());
            return rows.getString(1);
        }
    }
}
