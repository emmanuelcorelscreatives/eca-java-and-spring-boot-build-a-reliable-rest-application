-- Fault injection ONLY in the disposable lab database. The trigger verifies
-- the stock UPDATE has already reached PostgreSQL before rejecting the insert.
CREATE FUNCTION lab_reject_reservation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (SELECT available_quantity FROM inventory_item WHERE id = NEW.inventory_item_id) <> 6 THEN
        RAISE EXCEPTION 'lab expected flushed stock of 6' USING ERRCODE = 'P2018';
    END IF;
    RAISE EXCEPTION 'lab forced reservation insert failure after stock flush' USING ERRCODE = 'P2019';
END;
$$;
CREATE TRIGGER lab_reject_reservation BEFORE INSERT ON reservation
FOR EACH ROW EXECUTE FUNCTION lab_reject_reservation();
