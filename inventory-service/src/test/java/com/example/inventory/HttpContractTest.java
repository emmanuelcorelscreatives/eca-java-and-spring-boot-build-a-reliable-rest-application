package com.example.inventory;

import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.beans.factory.annotation.Value;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;
import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@org.springframework.test.context.ActiveProfiles("memory")
@Timeout(30)
class HttpContractTest {
    @Value("${local.server.port}") int port;
    private final HttpClient client = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3)).build();
    private final JsonMapper json = JsonMapper.builder().build();

    HttpResponse<String> send(String path, String body) throws Exception {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
                .timeout(Duration.ofSeconds(5));
        if (body != null) request.header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(body));
        return client.send(request.build(), HttpResponse.BodyHandlers.ofString());
    }
    JsonNode body(HttpResponse<String> response) throws Exception {
        return json.readTree(response.body());
    }

    @Test void happyPathAndAllRejectionsPreserveStock() throws Exception {
        var initial = send("/api/inventory/PEN-01", null);
        assertEquals(200, initial.statusCode());
        assertEquals(10, body(initial).path("available").asInt());
        for (String invalid : new String[]{
                "{\"sku\":\"PEN-01\",\"quantity\":0}",
                "{\"sku\":\"PEN-01\",\"quantity\":-1}",
                "{\"quantity\":2}", "{\"sku\":\"PEN-01\"}",
                "{\"sku\":\" \",\"quantity\":1}",
                "{\"sku\":\"PEN-01\",\"quantity\":null}"}) {
            var response = send("/api/reservations", invalid);
            assertEquals(400, response.statusCode(), invalid);
            assertEquals("VALIDATION_FAILED", body(response).path("code").asText());
            assertEquals("Request validation failed", body(response).path("message").asText());
            assertEquals("/api/reservations", body(response).path("path").asText());
            assertFalse(body(response).path("violations").isEmpty());
        }
        for (String invalid : new String[]{"{", "null", "[]",
                "{\"sku\":\"PEN-01\",\"quantity\":\"several\"}",
                "{\"sku\":\"PEN-01\",\"quantity\":1.5}",
                "{\"sku\":\"PEN-01\",\"quantity\":\"2\"}",
                "{\"sku\":\"PEN-01\",\"quantity\":1,\"status\":\"CONFIRMED\"}"}) {
            var response = send("/api/reservations", invalid);
            assertEquals(400, response.statusCode(), invalid);
            assertEquals("INVALID_REQUEST", body(response).path("code").asText());
        }
        var unknown = send("/api/reservations", "{\"sku\":\"MUG-02\",\"quantity\":1}");
        assertEquals(404, unknown.statusCode());
        assertEquals("NOT_FOUND", body(unknown).path("code").asText());
        var shortage = send("/api/reservations", "{\"sku\":\"PEN-01\",\"quantity\":11}");
        assertEquals(409, shortage.statusCode());
        assertEquals("INSUFFICIENT_STOCK", body(shortage).path("code").asText());
        assertEquals(10, body(send("/api/inventory/PEN-01", null)).path("available").asInt());
        var created = send("/api/reservations", "{\"sku\":\"PEN-01\",\"quantity\":3}");
        assertEquals(201, created.statusCode());
        assertEquals("PEN-01", body(created).path("sku").asText());
        assertEquals(3, body(created).path("quantity").asInt());
        String location = created.headers().firstValue("Location").orElseThrow();
        assertEquals("/api/reservations/" + body(created).path("id").asLong(), location);
        var read = send(location, null);
        assertEquals(200, read.statusCode());
        assertEquals(body(created), body(read));
        assertEquals(7, body(send("/api/inventory/PEN-01", null)).path("available").asInt());
        assertEquals(404, send("/api/inventory/MISSING", null).statusCode());
        assertEquals(404, send("/api/reservations/999999", null).statusCode());
        assertEquals(400, send("/api/reservations/not-a-number", null).statusCode());
    }

    @Test void memoryDoesNotPretendToPersistRequestKeys() throws Exception {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + "/api/reservations"))
                .timeout(Duration.ofSeconds(5)).header("Content-Type", "application/json")
                .header("Idempotency-Key", "memory-key")
                .POST(HttpRequest.BodyPublishers.ofString("{\"sku\":\"PEN-01\",\"quantity\":1}")).build();
        var response = client.send(request, HttpResponse.BodyHandlers.ofString());
        assertEquals(400, response.statusCode());
        assertEquals("INVALID_REQUEST", body(response).path("code").asText());
    }

    @Test void healthIsMinimal() throws Exception {
        var response = send("/actuator/health", null);
        assertEquals(200, response.statusCode());
        assertEquals("UP", body(response).path("status").asText());
        assertFalse(body(response).has("components"));
        assertFalse(body(response).has("details"));
        assertEquals(404, send("/actuator/env", null).statusCode());
    }
}
