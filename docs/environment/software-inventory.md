# Software inventory | Windows host, 2026-12-25

PATH, selected installed-app registrations, Windows services and recognised version commands were checked. Ready applies only to the operation shown. Unknown means no confirmation in these checks. Other environments, containers and personal folders were not searched.

| Tool and purpose | Observation | Reuse decision and next action |
|---|---|---|
| Python, synthetic data | Ready 3.13.7, tests passed | Reuse if project dependencies resolve in a fresh environment |
| py, optional launcher | Ready 3.13.7 runtime | Reuse to select interpreter |
| pip, dependency management | Ready 25.2 via Python | Use isolated pip later |
| Git, versioning | Ready 2.48.1.windows.1 | Reuse existing authentication. Commit identity supplied per command |
| VS Code, optional editor | Ready 1.120.0 CLI | Reuse, verify interpreter later |
| Docker client and Engine, container option | CLI undetected, Engine unknown | Check runtime choice before installing. Verify local Engine separately |
| Compose, optional orchestration | Standalone undetected, plugin unverified without CLI | Verify compose version and configuration later |
| WSL, Linux option | Missing, status exit 50 despite launcher | WSL route blocked until separately approved setup |
| PostgreSQL client, SQL tests | psql and pg_isready undetected | Locate or provide an isolated client later |
| PostgreSQL server, live data | No matching Windows service, postgres undetected | Check other runtime or provision separate server later and test connection |
| pgvector, similarity | Unknown | Check extension availability in a future dedicated database |
| Kafka, streaming | Native scripts undetected, container availability unknown | Select broker runtime and test replay |
| Java, native Kafka option | Ready OpenJDK 21.0.10 version | Check selected broker compatibility first |
| Node.js and npm, UI | Ready 20.19.5 and 10.8.2, demo passed in Node | Verify maintained runtime and Next.js compatibility before setup |
| Ollama, inference | Undetected, no listener on proposed port | Model availability unknown. Check local models only after runtime confirmation |
| Databricks CLI, optional automation | Undetected | Use SQL editor for assessment |
| scikit-learn, forecasting | Ready 1.7.2 import | Recreate in isolation, validate dependencies and MLflow later |
| FastAPI, MLflow, PySpark, Kafka clients, psycopg | Selected packages absent from inspected Python metadata | Determine local versus cloud requirements before installation |
| Next.js and Mailpit | Deferred | Check project-local frontend and notification sandbox later |

No other project was opened. Reuse compatible binaries only. Keep databases, volumes, environments, authentication configuration and model storage separate. No new installation is approved by this inventory.
