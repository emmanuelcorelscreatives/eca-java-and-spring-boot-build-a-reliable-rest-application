package com.example.inventory.security;

import java.security.Principal;
import java.util.Map;
import org.springframework.context.annotation.Profile;
import org.springframework.security.web.csrf.CsrfToken;
import org.springframework.web.bind.annotation.*;

@RestController
@Profile("secured & postgres")
public class SessionController {
    @GetMapping("/csrf")
    Map<String, String> csrf(CsrfToken token) {
        return Map.of("header", token.getHeaderName(), "parameter", token.getParameterName(), "token", token.getToken());
    }
    @GetMapping("/session")
    Map<String, String> session(Principal principal) { return Map.of("user", principal.getName()); }
}
