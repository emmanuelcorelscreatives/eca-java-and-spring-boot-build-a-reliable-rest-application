-- Explicit synthetic seed, never a migration or an application startup reset.
INSERT INTO inventory_item (sku, available_quantity) VALUES ('PEN-01', 10);
INSERT INTO inventory_item (sku, available_quantity)
SELECT 'FIX-' || lpad(n::text, 2, '0'), 2 FROM generate_series(1, 24) AS n;
