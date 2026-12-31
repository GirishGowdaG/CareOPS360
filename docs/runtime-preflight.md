# Runtime preflight

For the installed daily task see [Windows operations](desktop-deployment.md). These checks cover a fresh local setup.


 Check runtime and smoke tests first. Check official licences, image architectures and immutable SHA256 digests for pgvector PostgreSQL 16, Apache Kafka and Mailpit. Set PG_DIGEST, KAFKA_DIGEST and MAILPIT_DIGEST to the 64 hex characters. Supply PG_BOOTSTRAP_PASSWORD privately and a stable KRAFT_CLUSTER_ID. Never commit values.

Run scripts/infra.ps1 check, review capacity, then up and verify. Use stop to preserve volumes.

The migration requires a fresh dedicated database. Add a checksum ledger and isolated login roles before integration.

A single plaintext broker is only suitable for isolated synthetic exercises. Test outside the container via the host listener. Verify three ordered events, rollback, denied DDL, vector extension, restart persistence and both Mailpit deliveries. No live runtime verification yet.
