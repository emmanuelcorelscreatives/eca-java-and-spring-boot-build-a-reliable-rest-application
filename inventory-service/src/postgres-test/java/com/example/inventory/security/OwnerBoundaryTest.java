package com.example.inventory.security;

import java.util.NoSuchElementException;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.AuthorityUtils;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.access.AccessDeniedException;
import static org.junit.jupiter.api.Assertions.*;

/** Isolated policy unit tests, not a substitute for real session/HTTP ownership checks. */
class OwnerBoundaryTest {
    private CallerIdentity secured() {
        var environment = new MockEnvironment();
        environment.setActiveProfiles("postgres", "secured");
        return new CallerIdentity(environment);
    }
    private void login(String user, String role) {
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken(user, "not-a-live-credential",
                        AuthorityUtils.createAuthorityList(role)));
    }
    @AfterEach void cleanup() { SecurityContextHolder.clearContext(); }

    @Test void authenticatedOwnerMayReadOwnReservation() {
        login("alice", "ROLE_CUSTOMER");
        assertEquals("alice", secured().customer());
        assertDoesNotThrow(() -> secured().requireOwner("alice"));
    }
    @Test void anotherCustomerIsNotFound() {
        login("bob", "ROLE_CUSTOMER");
        assertThrows(NoSuchElementException.class, () -> secured().requireOwner("alice"));
    }
    @Test void operatorReadsButCannotActAsCustomer() {
        login("operator", "ROLE_OPERATOR");
        assertDoesNotThrow(() -> secured().requireOwner("alice"));
        assertThrows(AccessDeniedException.class, () -> secured().customer());
    }
    @Test void absentIdentityFailsClosed() {
        assertThrows(AccessDeniedException.class, () -> secured().customer());
        assertThrows(AccessDeniedException.class, () -> secured().requireOwner("alice"));
    }
    @Test void legacyIdentityIsExplicitSyntheticBaseline() {
        var environment = new MockEnvironment();
        environment.setActiveProfiles("postgres");
        var identity = new CallerIdentity(environment);
        assertEquals("local-learner", identity.customer());
        assertDoesNotThrow(() -> identity.requireOwner("local-learner"));
    }
}
