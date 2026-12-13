-- Only the disposable reliability database. Sequence counts survive rollback
-- and measure real PostgreSQL insert attempts (not reservation side effects).
CREATE SEQUENCE lab_once_attempts;
CREATE SEQUENCE lab_always_attempts;
CREATE SEQUENCE lab_hard_attempts;
CREATE FUNCTION lab_reservation_retry_fault() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE item_sku text;
BEGIN
    SELECT sku INTO item_sku FROM inventory_item WHERE id = NEW.inventory_item_id;
    IF item_sku = 'ONCE' AND nextval('lab_once_attempts') = 1 THEN
        RAISE EXCEPTION 'lab first insert serialization failure' USING ERRCODE = '40001';
    ELSIF item_sku = 'ALWAYS' THEN
        PERFORM nextval('lab_always_attempts');
        RAISE EXCEPTION 'lab persistent serialization failure' USING ERRCODE = '40001';
    ELSIF item_sku = 'HARD' THEN
        PERFORM nextval('lab_hard_attempts');
        RAISE EXCEPTION 'lab nontransient failure' USING ERRCODE = 'P2025';
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER lab_reservation_retry_fault BEFORE INSERT ON reservation
FOR EACH ROW EXECUTE FUNCTION lab_reservation_retry_fault();
