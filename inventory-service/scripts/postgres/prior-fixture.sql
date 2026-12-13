-- Run after V1 and before V2 in the disposable prior database only.
INSERT INTO inventory_item (sku, available_quantity, version) VALUES ('PEN-01', 8, 1);
INSERT INTO reservation (inventory_item_id, customer_id, requested_quantity)
SELECT id, 'prior-fixture', 2 FROM inventory_item WHERE sku = 'PEN-01';
