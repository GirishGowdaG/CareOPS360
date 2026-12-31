-- Dedicated fresh careops database only. Run once as bootstrap administrator.
BEGIN;
DO $$ BEGIN IF current_database() <> 'careops' THEN RAISE EXCEPTION 'wrong database'; END IF; END $$;
CREATE EXTENSION IF NOT EXISTS vector;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE ROLE co_migrate NOLOGIN;
CREATE ROLE co_reader NOLOGIN;
CREATE ROLE co_app NOLOGIN;
CREATE ROLE co_writer NOLOGIN;
CREATE SCHEMA co AUTHORIZATION co_migrate;
SET LOCAL ROLE co_migrate;
CREATE TABLE co.events(site text NOT NULL, event_id uuid NOT NULL, encounter text NOT NULL, version int NOT NULL CHECK(version>0), payload jsonb NOT NULL, received timestamptz DEFAULT now(), PRIMARY KEY(site,event_id));
CREATE TABLE co.beds(site text NOT NULL, encounter text NOT NULL, version int NOT NULL CHECK(version>0), bed text, closed boolean NOT NULL, PRIMARY KEY(site,encounter), UNIQUE(site,bed), CHECK(closed=(bed IS NULL)));
CREATE TABLE co.review(site text NOT NULL, event_id uuid NOT NULL, reason text NOT NULL, payload jsonb NOT NULL, logged timestamptz DEFAULT now());
CREATE TABLE co.policies(site text NOT NULL, role_scope text NOT NULL, document text NOT NULL, revision text NOT NULL, section text NOT NULL, chunk_id int NOT NULL, model text NOT NULL, body text NOT NULL, embedding vector NOT NULL, PRIMARY KEY(site,role_scope,document,revision,section,chunk_id,model));
GRANT USAGE ON SCHEMA co TO co_reader,co_app,co_writer;
GRANT SELECT,INSERT ON co.events,co.review TO co_writer;
GRANT SELECT,INSERT,UPDATE ON co.beds TO co_writer;
-- No application data grants until hospital and role isolation tests pass.
COMMIT;
