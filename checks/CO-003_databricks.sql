-- Inspect an existing Databricks Free Edition SQL context. Run one statement at a time.
SELECT current_catalog() AS active_catalog,
       current_schema() AS active_schema;
SHOW CATALOGS;
SHOW SCHEMAS;
SHOW VOLUMES;
SHOW TABLES;

-- Optional. Substitute names of existing objects you can inspect.
-- SHOW GRANTS ON SCHEMA `your_catalog`.`your_schema`;
-- SHOW GRANTS ON VOLUME `your_catalog`.`your_schema`.`your_volume`;
-- DESCRIBE DETAIL `your_catalog`.`your_schema`.`existing_delta_table`;
