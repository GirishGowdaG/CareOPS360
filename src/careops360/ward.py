"""Hospital-scoped state machine shared by live projection and reconciliation."""

import json
from dataclasses import dataclass, field
from typing import Literal, Self

from pydantic import model_validator

from careops360.contracts.admission import EventFields


class Change(EventFields):
    # Common wire fields and timestamp parsing come from the existing admission contract.
    event_type: Literal["ADMIT", "TRANSFER", "DISCHARGE"]
    previous_bed: str | None = None

    @model_validator(mode="after")
    def transition(self) -> Self:
        if int(self.event_id[-2:]) != self.source_version:
            raise ValueError("event version mismatch")
        if self.bed_id == "B00":
            raise ValueError("invalid bed")
        if self.event_type == "ADMIT":
            if self.source_version != 1 or self.previous_bed is not None:
                raise ValueError("invalid opening version")
        elif self.event_type == "TRANSFER":
            if not self.previous_bed or self.previous_bed == self.bed_id:
                raise ValueError("transfer requires two different beds")
        elif self.previous_bed is not None:
            raise ValueError("discharge uses bed_id only")
        return self

    @property
    def key(self) -> str:
        return f"{self.hospital_id}|{self.encounter_id}"

    def canonical(self) -> str:
        return json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("duplicate property")
        result[name] = value
    return result


def decode(raw: bytes) -> Change:
    return Change.model_validate(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys))


@dataclass(frozen=True)
class Stay:
    version: int
    bed: str | None


@dataclass
class Ward:
    hospital: str
    staffed: set[str]
    threshold: int = 85
    stays: dict[str, Stay] = field(default_factory=dict)
    seen: dict[str, str] = field(default_factory=dict)
    alerts: list[str] = field(default_factory=list)

    @property
    def occupied(self) -> int:
        return sum(s.bed is not None for s in self.stays.values())

    def apply(self, event: Change) -> str:
        if event.hospital_id != self.hospital:
            raise ValueError("hospital mismatch")
        old = self.seen.get(event.event_id)
        if old is not None:
            return "duplicate" if old == event.canonical() else "conflict"
        prior = self.stays.get(event.encounter_id)
        version = prior.version if prior else 0
        if event.source_version <= version:
            return "late"
        if event.source_version != version + 1:
            return "gap"
        if prior and prior.bed is None:
            return "closed"
        if event.bed_id not in self.staffed:
            return "unknown bed"
        if event.event_type == "DISCHARGE":
            if prior is None or prior.bed != event.bed_id:
                return "wrong bed"
            target = None
        else:
            if event.event_type == "TRANSFER" and (not prior or event.previous_bed != prior.bed):
                return "wrong bed"
            if any(s.bed == event.bed_id for s in self.stays.values()):
                return "occupied"
            target = event.bed_id
        before = self.occupied
        self.stays[event.encounter_id] = Stay(event.source_version, target)
        self.seen[event.event_id] = event.canonical()
        if before * 100 < self.threshold * len(self.staffed) <= self.occupied * 100:
            self.alerts.append(event.event_id)
        return "applied"
