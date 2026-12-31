-- Apply on the dedicated synthetic database after 001_runtime.sql.
BEGIN;
DO $$ BEGIN IF current_database() <> 'careops' THEN RAISE EXCEPTION 'wrong database'; END IF; END $$;
SET LOCAL ROLE co_migrate;
ALTER TABLE co.events ALTER COLUMN event_id TYPE text USING event_id::text;
ALTER TABLE co.review ALTER COLUMN event_id TYPE text USING event_id::text;
CREATE TABLE co.hospitals(site text PRIMARY KEY, threshold int NOT NULL CHECK(threshold BETWEEN 1 AND 100));
CREATE TABLE co.staffed(site text REFERENCES co.hospitals, bed text, PRIMARY KEY(site,bed));
INSERT INTO co.hospitals SELECT 'H'||lpad(i::text,2,'0'),85 FROM generate_series(1,10) i;
INSERT INTO co.staffed SELECT site, 'B'||lpad(i::text,2,'0') FROM co.hospitals CROSS JOIN generate_series(1,10) i;
ALTER TABLE co.beds ADD FOREIGN KEY(site,bed) REFERENCES co.staffed;
CREATE TABLE co.deliveries(topic text, part int, pos bigint, raw bytea, outcome text NOT NULL,
  received timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(topic,part,pos));
CREATE TABLE co.changes(seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 site text REFERENCES co.hospitals, event_id text, occupied int NOT NULL, staffed int NOT NULL,
 occurred timestamptz NOT NULL, recorded timestamptz DEFAULT clock_timestamp(), UNIQUE(site,event_id));
CREATE TABLE co.alerts(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, site text REFERENCES co.hospitals,
 kind text NOT NULL, incident text NOT NULL, opened timestamptz NOT NULL DEFAULT clock_timestamp(),
 delivered timestamptz, actor text, acknowledged timestamptz, resolved timestamptz,
 tries int NOT NULL DEFAULT 0, retry_at timestamptz DEFAULT now(), UNIQUE(site,kind,incident));
CREATE TABLE co.reports(site text REFERENCES co.hospitals, release_id text, section text,
 body jsonb NOT NULL, published timestamptz NOT NULL, PRIMARY KEY(site,release_id,section));
GRANT SELECT ON co.hospitals,co.staffed,co.changes,co.alerts,co.deliveries TO co_writer;
GRANT INSERT ON co.changes,co.alerts,co.deliveries,co.reports TO co_writer;
GRANT UPDATE(outcome) ON co.deliveries TO co_writer;
GRANT UPDATE(delivered,tries,retry_at,resolved) ON co.alerts TO co_writer;
GRANT SELECT ON co.changes,co.alerts,co.reports,co.policies TO co_app;
GRANT UPDATE(actor,acknowledged) ON co.alerts TO co_app;
GRANT SELECT ON co.changes,co.reports TO co_reader;
COMMIT;
