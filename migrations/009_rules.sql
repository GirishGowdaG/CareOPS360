BEGIN;
SET LOCAL ROLE co_migrate;
CREATE TABLE co.rule_state(
 site text REFERENCES co.hospitals, kind text, entity text, observed_on date NOT NULL,
 reading bigint NOT NULL CHECK(reading>=0), boundary bigint NOT NULL CHECK(boundary>=0),
 active_id bigint REFERENCES co.alerts, PRIMARY KEY(site,kind,entity)
);
GRANT SELECT,INSERT,UPDATE ON co.rule_state TO co_writer;
COMMIT;
