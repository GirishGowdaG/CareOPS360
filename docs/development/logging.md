# Reading a smoke run

Standard output contains one JSON result. Standard error carries the operational logs so an automated caller can parse the result directly. The default INFO level emits start and completion events. WARNING suppresses normal events. Input failures log ERROR. Configuration failures return a safe summary before logging is configured.

A UUID connects one execution's events. UTC timestamp, level, application, environment, module, event, message, status, record count and elapsed milliseconds help locate a failure. The dedicated CLI logger replaces its previous handler on reconfiguration. It leaves the root logger alone.

Only approved fields and fixed failure labels are emitted. Never put secrets in application labels. No raw records, filenames, exception text or credentials are required. A parsed but rejected object counts as one rejected record. Invalid JSON and unreadable files count as zero records read.

Repeated JSON property names, including identical values and nested duplicates, fail during decoding. The CLI returns exit 1 with Invalid JSON and all counters zero. It never logs the offending key or its values.
