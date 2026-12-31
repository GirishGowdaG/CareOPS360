"""Independent CSV and event reconciliation with immutable source manifests."""

import hashlib
import json
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from careops360.ward import Change, Ward

SOURCES = {"postgres", "csv", "json", "rest", "events"}


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    hospital_id: str = Field(pattern=r"^H(0[1-9]|10)$")
    encounter_id: str = Field(pattern=r"^ENC-[0-9]{3}$")
    version: int = Field(gt=0)
    status: Literal["ADMITTED", "DISCHARGED"]
    bed: str | None = Field(pattern=r"^B[0-9]{2}$")
    admitted: datetime
    changed: datetime

    def valid(self) -> bool:
        return (
            self.admitted.tzinfo is not None
            and self.changed.tzinfo is not None
            and self.admitted <= self.changed
            and (self.bed is None) == (self.status == "DISCHARGED")
        )


@dataclass(frozen=True)
class Result:
    confirmed: list[Snapshot]
    held: dict[str, str]


def reconcile(events: Iterable[Change], rows: Iterable[Snapshot], beds: set[str]) -> Result:
    histories: dict[str, dict[int, Change]] = defaultdict(dict)
    peers: dict[str, dict[int, Snapshot]] = defaultdict(dict)
    held: dict[str, str] = {}
    confirmed = []
    for event in events:
        versions = histories[event.key]
        if versions.setdefault(event.source_version, event) != event:
            held[event.key] = "event conflict"
    for row in rows:
        key = f"{row.hospital_id}|{row.encounter_id}"
        if not row.valid() or peers[key].setdefault(row.version, row) != row:
            held[key] = "invalid or conflicting CSV"
    for key in sorted(histories.keys() | peers.keys()):
        if key in held:
            continue
        history, feed = histories[key], peers[key]
        if not history or not feed:
            held[key] = "missing event" if not history else "missing CSV"
            continue
        if 1 not in history or not feed.keys() <= history.keys():
            held[key] = "missing authoritative version"
            continue
        first = history[1]
        ward = Ward(first.hospital_id, beds)
        last = first.occurred_at
        for version, event in sorted(history.items()):
            outcome = ward.apply(event)
            if outcome != "applied" or event.occurred_at < last:
                held[key] = "invalid transition or time"
                break
            last = event.occurred_at
            bed = ward.stays[first.encounter_id].bed
            state = Snapshot(
                hospital_id=first.hospital_id,
                encounter_id=first.encounter_id,
                admitted=first.occurred_at,
                changed=last,
                version=version,
                bed=bed,
                status="ADMITTED" if bed else "DISCHARGED",
            )
            if version in feed and state != feed[version]:
                held[key] = "peer conflict"
                break
        else:
            confirmed.append(state)
    return Result(confirmed, held)


@dataclass(frozen=True)
class Entry:
    source_id: str
    batch_id: int
    business_date_ist: date
    path: str
    sha256: str
    byte_count: int
    row_count: int
    lower_exclusive: int
    upper_inclusive: int
    total_paise: int
    produced_at_utc: str
    schema_version: int = 1


def stage(
    root: Path, batch: int, day: date, inputs: dict[str, tuple[bytes, int, int, int, int]]
) -> Path:
    """Inputs supply immutable file bytes, rows, lower, upper and paise from source controls."""
    if set(inputs) != SOURCES or batch < 1:
        raise ValueError("five inputs required")
    manifest = root / f"batch-{batch}.json"
    entries = []
    for source, (body, count, low, high, total) in sorted(inputs.items()):
        if high < low or count < 0 or not body:
            raise ValueError("invalid source bounds")
        folder = root / source / day.isoformat() / str(batch)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / "payload"
        if not target.exists():
            with target.open("xb") as output:
                output.write(body)
        if target.read_bytes() != body:
            raise ValueError("changed immutable file")
        entries.append(
            Entry(
                source,
                batch,
                day,
                target.relative_to(root).as_posix(),
                hashlib.sha256(body).hexdigest(),
                len(body),
                count,
                low,
                high,
                total,
                datetime.now(UTC).isoformat(),
            )
        )
    raw = [asdict(entry) for entry in entries]
    if manifest.exists():
        prior = json.loads(manifest.read_text(encoding="utf8"))
        for record in raw:
            record["produced_at_utc"] = next(
                x["produced_at_utc"] for x in prior if x["source_id"] == record["source_id"]
            )
        if json.loads(json.dumps(raw, default=str)) != prior:
            raise ValueError("changed manifest")
    else:
        with manifest.open("x", encoding="utf8") as stream:
            json.dump(raw, stream, default=str, sort_keys=True)
    return manifest
