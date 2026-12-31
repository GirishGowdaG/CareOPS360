BEGIN;
SET LOCAL ROLE co_migrate;
ALTER TABLE co.policies ADD COLUMN approved boolean NOT NULL DEFAULT false,
 ADD COLUMN valid_from date NOT NULL DEFAULT CURRENT_DATE, ADD COLUMN valid_until date,
 ADD COLUMN owner_name text, ADD COLUMN content_hash text,
 ADD CONSTRAINT valid_window CHECK(valid_until IS NULL OR valid_until>valid_from);
GRANT INSERT,UPDATE,SELECT ON co.policies TO co_writer;
COMMIT;
