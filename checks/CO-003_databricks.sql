-- Run individually on an existing Free Edition SQL warehouse.
SELECT current_catalog() AS active_catalog,
       current_schema() AS active_schema,
       1 AS sql_ok;
SHOW CATALOGS;
SHOW SCHEMAS;
SHOW VOLUMES;
SHOW TABLES;

-- Optional metadata only. Replace each placeholder with a visible existing object.
-- SHOW GRANTS ON SCHEMA `your_catalog`.`your_schema`;
-- SHOW GRANTS ON VOLUME `your_catalog`.`your_schema`.`your_volume`;
-- DESCRIBE DETAIL `your_catalog`.`your_schema`.`existing_delta_table`;
-- Record only privilege flags and format. Hide principals, IDs and storage locations.
