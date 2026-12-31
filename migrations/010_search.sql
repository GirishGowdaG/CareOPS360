BEGIN;
SET LOCAL ROLE co_migrate;
CREATE FUNCTION co.search_guide(p_site text,p_role text,p_model text,p_document text,q public.vector)
RETURNS TABLE(document text,revision text,section text,body text,distance double precision)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 WITH allowed AS MATERIALIZED (
 SELECT p.* FROM co.policies p WHERE p.site=p_site AND p.role_scope=p_role AND p.approved
 AND p.valid_from<=CURRENT_DATE AND p.valid_until>CURRENT_DATE AND p.model=p_model
 AND p.document=p_document AND p.section='2')
 SELECT a.document,a.revision,a.section,a.body,a.embedding OPERATOR(public.<=>) q AS distance
 FROM allowed a ORDER BY distance,a.revision,a.chunk_id LIMIT 1
$$;
REVOKE ALL ON FUNCTION co.search_guide FROM PUBLIC;
REVOKE SELECT ON co.policies FROM co_app;
GRANT EXECUTE ON FUNCTION co.search_guide TO co_app,co_writer;
COMMIT;
