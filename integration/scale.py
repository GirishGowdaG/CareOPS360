"""Bounded throughput measurement of synthetic admission storage, independent of live latency."""

import resource
import shutil
import time

import numpy as np
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake


def measure(root):
    start = time.monotonic()
    total = 0
    target = root / "scale"
    for base in range(0, 3000000, 50000):
        if (
            shutil.disk_usage(root).free < 2_000_000_000
            or resource.getrusage(resource.RUSAGE_SELF).ru_maxrss > 3_000_000
        ):
            break
        ids = np.arange(base, base + 50000, dtype=np.int64)
        table = pa.table(
            {
                "encounter": ids,
                "hospital": (ids % 10) + 1,
                "day": (ids // 10) % 365,
                "duration_minutes": (ids * 17) % 1440 + 1,
            }
        )
        write_deltalake(str(target), table, mode="append")
        total += len(ids)
    if total:
        dataset = DeltaTable(str(target)).to_pyarrow_dataset()
        assert dataset.count_rows() == total
        counts = np.zeros(11, dtype=np.int64)
        for batch in dataset.to_batches(columns=["hospital"], batch_size=50000):
            counts += np.bincount(batch.column(0).to_numpy(), minlength=11)
        assert all(counts[1:] == total // 10)
    elapsed = time.monotonic() - start
    size = sum(f.stat().st_size for f in target.rglob("*") if f.is_file())
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(
        f"::notice::Delta storage only {total} rows in {elapsed:.2f}s, {size} bytes, process peak {peak} KiB, {total / elapsed:.0f} rows/s"
    )
