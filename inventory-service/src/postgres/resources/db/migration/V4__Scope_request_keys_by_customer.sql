-- Preserve V3 keys under the legacy synthetic identity; never reassign old reservations.
ALTER TABLE reservation_request ADD COLUMN customer_id varchar(128) NOT NULL DEFAULT 'local-learner';
ALTER TABLE reservation_request ALTER COLUMN customer_id DROP DEFAULT;
ALTER TABLE reservation_request DROP CONSTRAINT reservation_request_pkey;
ALTER TABLE reservation_request ADD PRIMARY KEY (customer_id, request_key);
