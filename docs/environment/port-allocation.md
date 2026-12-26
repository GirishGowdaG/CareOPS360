# Local TCP ports | 2026-12-25

Windows local listener enumeration found no listener on any proposed port. This snapshot neither reserves a port nor guarantees a successful bind. Recheck before setup. Bind to loopback only.

| Service | Proposed | Candidate if busy |
|---|---:|---:|
| PostgreSQL | 5432 | 15432 |
| Kafka | 9092 | 19092 |
| FastAPI | 8000 | 18000 |
| Next.js | 3000 | 13000 |
| Ollama | 11434 | 21434 |
| Mailpit SMTP | 1025 | 11025 |
| Mailpit web | 8025 | 18025 |

Alternates are untested. If needed, verify the alternate locally and change only project configuration including client URLs and Kafka advertised listeners. Leave existing processes running.
