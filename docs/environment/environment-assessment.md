# Step 01 | CO-003 | Conditional feasibility

**Assessment complete, 2026-12-26 UTC.** The owner confirmed the Windows PC. The [hardware snapshot](hardware-assessment.md), [software inventory](software-inventory.md), [port checks](port-allocation.md) and [Free Edition results](databricks-feasibility.md) establish a baseline for H01. No infrastructure was provisioned. Review the [budget](cost-estimation.md), [risks](risk-register.md) and [memory estimates](resource-planning.md) before setup.

| Capability | Decision | Evidence and next proof |
|---|---|---|
| Live streaming | CONDITIONAL | Python and Node work. WSL is missing. Check native Kafka with Java or a separately approved container runtime. Later verify one producer, one consumer, a dedicated PostgreSQL transaction, FastAPI and Next.js with duplicate and restart tests |
| Batch | CONDITIONAL | Free SQL and metadata work. Test a small synthetic manifest transfer to a dedicated volume, finite PySpark ingestion, Delta MERGE replay and gated Gold release via a Job later |
| ML prediction | READY FOR NEXT TEST | Local scikit-learn imports. Verify cloud dependencies and MLflow, with isolated local training as fallback. Later score seven horizons chronologically versus last week and store versioned forecasts in Delta |
| RAG | UNVERIFIED | GPU visible, model and pgvector availability unknown. In a separate session later measure embedding and inference memory, index only approved synthetic text, test retrieval, citations and role denial |

Use Databricks Free Edition for analytics and local streaming for live events. Prefer Unity Catalog storage, Delta and SQL, finite Lakeflow Jobs with local scheduling, and PySpark plus SQL. Keep the first run small. Delay scale until correctness, memory, throughput and quota are measured. These are proposed tests. No deployment or production readiness is implied.

See [validation](https://github.com/GirishGowdaG/CareOPS360/blob/b258dff2e9a9e2a1049acc6564d7508fa50538f2/docs/step-summaries/step-01-environment-assessment.md) and the [repeatable walkthrough](manual-verification-guide.md).
