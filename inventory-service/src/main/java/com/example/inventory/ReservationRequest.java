package com.example.inventory;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;

public record ReservationRequest(
        @NotBlank @Size(max = 64) String sku,
        @NotNull @Positive Integer quantity) {}
