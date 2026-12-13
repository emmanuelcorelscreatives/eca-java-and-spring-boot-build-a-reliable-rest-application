package com.example.inventory;

import java.util.List;
import java.util.NoSuchElementException;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

@RestControllerAdvice
public class ApiErrors {
    public record Violation(String field, String message) {}
    public record ApiError(String code, String message, String path, List<Violation> violations) {}

    @ExceptionHandler(MethodArgumentNotValidException.class)
    ResponseEntity<ApiError> invalid(MethodArgumentNotValidException error,
                                     HttpServletRequest request) {
        List<Violation> violations = error.getBindingResult().getFieldErrors().stream()
                .map(e -> new Violation(e.getField(), e.getDefaultMessage())).toList();
        return ResponseEntity.badRequest().body(new ApiError("VALIDATION_FAILED",
                "Request validation failed", request.getRequestURI(), violations));
    }

    @ExceptionHandler({HttpMessageNotReadableException.class,
            MethodArgumentTypeMismatchException.class, IllegalArgumentException.class})
    ResponseEntity<ApiError> malformed(Exception error, HttpServletRequest request) {
        return response(400, "INVALID_REQUEST", "Request could not be read", request);
    }

    @ExceptionHandler(NoSuchElementException.class)
    ResponseEntity<ApiError> missing(NoSuchElementException error, HttpServletRequest request) {
        return response(404, "NOT_FOUND", "Resource not found", request);
    }

    @ExceptionHandler(InventoryRuleException.class)
    ResponseEntity<ApiError> rule(InventoryRuleException error, HttpServletRequest request) {
        return error.reason() == InventoryRuleException.Reason.UNKNOWN_SKU
                ? response(404, "NOT_FOUND", "Resource not found", request)
                : response(409, "INSUFFICIENT_STOCK", "Not enough stock", request);
    }

    private ResponseEntity<ApiError> response(int status, String code, String message,
                                               HttpServletRequest request) {
        return ResponseEntity.status(status).body(new ApiError(code, message,
                request.getRequestURI(), List.of()));
    }
}
