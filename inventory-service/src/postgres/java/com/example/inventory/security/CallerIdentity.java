package com.example.inventory.security;

import org.springframework.context.annotation.Profile;
import org.springframework.core.env.Environment;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Component;

@Component
@Profile("postgres")
public class CallerIdentity {
    private final boolean secured;
    public CallerIdentity(Environment environment) {
        secured = environment.matchesProfiles("secured");
    }
    public String customer() {
        if (!secured) return "local-learner";
        var caller = SecurityContextHolder.getContext().getAuthentication();
        if (caller == null || !caller.isAuthenticated() || caller.getAuthorities().stream()
                .noneMatch(a -> a.getAuthority().equals("ROLE_CUSTOMER")))
            throw new AccessDeniedException("Customer identity required");
        return caller.getName();
    }
    public void requireOwner(String owner) {
        if (!secured) return;
        var caller = SecurityContextHolder.getContext().getAuthentication();
        if (caller == null || !caller.isAuthenticated()) throw new AccessDeniedException("Identity required");
        boolean operator = caller.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_OPERATOR"));
        if (!operator && !caller.getName().equals(owner)) throw new java.util.NoSuchElementException("Reservation not found");
    }
}
