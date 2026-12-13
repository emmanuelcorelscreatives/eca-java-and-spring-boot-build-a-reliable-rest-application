package com.example.inventory.persistence;

final class ReliabilityFailure extends RuntimeException {
    final String code;
    final int status;
    ReliabilityFailure(String code, int status) { super(code); this.code = code; this.status = status; }
}
