package com.example.inventory.security;

import java.util.List;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.*;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.core.userdetails.*;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.http.HttpMethod;

@Configuration
public class LabSecurity {
    // Explicit legacy educational baseline, not a secured deployment profile.
    @Bean @Profile("!secured")
    SecurityFilterChain baseline(HttpSecurity http) throws Exception {
        return http.authorizeHttpRequests(a -> a.anyRequest().permitAll())
                .csrf(c -> c.disable()).build();
    }

    @Bean @Profile("!secured")
    UserDetailsService noLegacyLogin() { return new InMemoryUserDetailsManager(); }

    @Bean @Profile("secured")
    UserDetailsService fixtures(@Value("${LAB_ALICE_PASSWORD}") String alice,
            @Value("${LAB_BOB_PASSWORD}") String bob,
            @Value("${LAB_OPERATOR_PASSWORD}") String operator) {
        for (String secret : List.of(alice, bob, operator))
            if (secret.length() < 16) throw new IllegalArgumentException("Synthetic fixture secret must have >=16 characters");
        if (alice.equals(bob) || alice.equals(operator) || bob.equals(operator))
            throw new IllegalArgumentException("Synthetic fixture secrets must be distinct");
        var encoder = PasswordEncoderFactories.createDelegatingPasswordEncoder();
        return new InMemoryUserDetailsManager(
                User.withUsername("alice").password(encoder.encode(alice)).roles("CUSTOMER").build(),
                User.withUsername("bob").password(encoder.encode(bob)).roles("CUSTOMER").build(),
                User.withUsername("operator").password(encoder.encode(operator)).roles("OPERATOR").build());
    }

    @Bean @Profile("secured")
    SecurityFilterChain secured(HttpSecurity http, org.springframework.core.env.Environment environment) throws Exception {
        String[] healthPaths = environment.matchesProfiles("readiness")
                ? new String[]{"/actuator/health", "/actuator/health/liveness", "/actuator/health/readiness"}
                : new String[]{"/actuator/health"};
        return http.authorizeHttpRequests(a -> a
                    .requestMatchers(healthPaths).permitAll()
                    .requestMatchers("/login", "/csrf").permitAll()
                    .requestMatchers("/api/operator/**", "/api/inventory").hasRole("OPERATOR")
                    .requestMatchers(HttpMethod.POST, "/api/reservations").hasRole("CUSTOMER")
                    .requestMatchers("/api/**", "/session").authenticated()
                    .anyRequest().denyAll())
                .cors(c -> c.configurationSource(request -> new org.springframework.web.cors.CorsConfiguration()))
                .requestCache(c -> c.disable())
                .formLogin(f -> f.successHandler((req, res, auth) -> res.setStatus(204))
                        .failureHandler((req, res, error) -> res.setStatus(401)))
                .logout(l -> l.logoutSuccessHandler((req, res, auth) -> res.setStatus(204)))
                .exceptionHandling(e -> e.authenticationEntryPoint((req, res, error) -> res.setStatus(401))
                        .accessDeniedHandler((req, res, error) -> res.setStatus(403)))
                .build(); // Session fixation protection, CSRF and same-origin defaults remain enabled.
    }
}
