package com.example.inventory.persistence;

import java.net.URI;
import java.net.ProxySelector;
import java.net.Proxy;
import java.net.SocketAddress;
import java.net.http.*;
import java.io.IOException;
import java.time.Duration;
import java.util.List;
import java.util.concurrent.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Profile;
import org.springframework.stereotype.Component;

/** Read-only HTTP practice dependency. Never accepts a public hostname/address. */
@Component
@Profile("postgres")
public class LocalAvailability {
    private final URI endpoint;
    private final HttpClient client;
    public LocalAvailability(@Value("${inventory.dependency-url:}") String url) {
        endpoint = url.isBlank() ? null : URI.create(url);
        if (endpoint != null && (!"http".equals(endpoint.getScheme())
                || !"127.0.0.1".equals(endpoint.getHost()) || endpoint.getPort() < 1
                || endpoint.getUserInfo() != null || !"/ready".equals(endpoint.getPath())
                || endpoint.getQuery() != null || endpoint.getFragment() != null))
            throw new IllegalArgumentException("Dependency must be an explicit loopback /ready URI");
        client = HttpClient.newBuilder().connectTimeout(Duration.ofMillis(200))
                .followRedirects(HttpClient.Redirect.NEVER).proxy(new ProxySelector() {
                    public List<Proxy> select(URI uri) { return List.of(Proxy.NO_PROXY); }
                    public void connectFailed(URI uri, SocketAddress address, IOException error) {}
                }).build();
    }
    void check() {
        if (endpoint == null) return; // Optional demonstration, not a fictional successful call.
        var request = HttpRequest.newBuilder(endpoint).timeout(Duration.ofMillis(200)).GET().build();
        var pending = client.sendAsync(request, HttpResponse.BodyHandlers.discarding());
        try {
            var response = pending.get(200, TimeUnit.MILLISECONDS);
            if (response.statusCode() != 200) throw new ReliabilityFailure("DEPENDENCY_UNAVAILABLE", 503);
        } catch (TimeoutException error) {
            throw new ReliabilityFailure("DEPENDENCY_TIMEOUT", 504);
        } catch (ExecutionException error) {
            if (error.getCause() instanceof HttpTimeoutException)
                throw new ReliabilityFailure("DEPENDENCY_TIMEOUT", 504);
            throw new ReliabilityFailure("DEPENDENCY_UNAVAILABLE", 503);
        } catch (InterruptedException error) {
            Thread.currentThread().interrupt();
            throw new ReliabilityFailure("DEPENDENCY_UNAVAILABLE", 503);
        } finally {
            pending.cancel(true);
        }
    }
}
