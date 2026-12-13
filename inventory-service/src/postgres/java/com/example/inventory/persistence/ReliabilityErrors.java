package com.example.inventory.persistence;

import java.util.List;
import jakarta.servlet.http.HttpServletRequest;
import com.example.inventory.ApiErrors;
import org.springframework.context.annotation.Profile;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestControllerAdvice
@Profile("postgres")
public class ReliabilityErrors {
    @ExceptionHandler(ReliabilityFailure.class)
    ResponseEntity<ApiErrors.ApiError> failure(ReliabilityFailure error, HttpServletRequest request) {
        return ResponseEntity.status(error.status).body(new ApiErrors.ApiError(
                error.code, "Reservation could not be completed", request.getRequestURI(), List.of()));
    }
}
