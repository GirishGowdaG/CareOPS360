# H01 memory budget

Planning estimates in GiB for small synthetic fixtures. Measure before committing to concurrency.

| Component | Estimate | Control |
|---|---:|---|
| Windows and desktop apps | 5–8 | Measure actual baseline before each session |
| Docker and WSL overhead | 1–2 | Count guest memory once |
| Kafka | 1–2 | One broker, short retention |
| PostgreSQL | 0.5–1 | Small connection pool |
| Python producer, consumer and API | 0.5–1 | Small batches |
| Next.js | 0.5–1.5 | Delay development server until API passes |
| Ollama | 3–8+ | Depends on weights, context and GPU placement |

Streaming adds roughly 3.5–7.5 GiB with containers. At the observed 4.67 GiB free, even the low estimate leaves only 1.17 GiB. Recheck after closing optional apps voluntarily. Reserve about 2 GiB free and pause expansion on paging or sustained lag. Start with H01 and measure peak memory, CPU, disk growth, lag and recovery before adding the UI. Test retrieval separately with Kafka idle. GPU memory cannot simply be added to RAM.

For 8 GiB use sequential components and tiny fixtures. At 16 GiB separate streaming and RAG. At 32 GiB or more test combined load only after individual runs pass. Measure bytes per record including logs, indexes and copies before extrapolating to ten hospitals or three million records.
