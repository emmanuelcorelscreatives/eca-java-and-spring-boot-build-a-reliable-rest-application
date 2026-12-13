-- One global synthetic-practice key namespace; no expiration or authenticated owner yet.
-- The request row and reservation link commit atomically with stock and audit.
CREATE TABLE reservation_request (
    request_key varchar(80) PRIMARY KEY,
    sku varchar(64) NOT NULL,
    quantity integer NOT NULL CHECK (quantity > 0),
    reservation_id bigint UNIQUE REFERENCES reservation(id),
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);
