import re
from datetime import UTC, date, datetime
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


class EventFields(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)
    event_id: str = Field(pattern=r"^EV-H[0-9]{2}-[0-9]{3}-[0-9]{2}$")
    hospital_id: str = Field(pattern=r"^H(0[1-9]|10)$")
    encounter_id: str = Field(pattern=r"^ENC-[0-9]{3}$")
    bed_id: str = Field(pattern=r"^B[0-9]{2}$")
    source_version: int = Field(gt=0)
    occurred_at: datetime

    @field_validator("occurred_at", mode="before")
    @classmethod
    def parse_instant(cls, value: object) -> datetime:
        if not isinstance(value, str) or not TIMESTAMP.fullmatch(value):
            raise ValueError("Expected a timestamp with seconds and timezone")
        try:
            return datetime.fromisoformat(value).astimezone(UTC)
        except (ValueError, OverflowError) as exc:
            raise ValueError("Invalid calendar instant") from exc

    @model_validator(mode="after")
    def consistent_ids(self) -> Self:
        _, hospital, encounter, _ = self.event_id.split("-")
        if hospital != self.hospital_id or self.encounter_id != f"ENC-{encounter}":
            raise ValueError("Event and stay identifiers disagree")
        return self

    def reporting_date(self, timezone: str = "Asia/Kolkata") -> date:
        return self.occurred_at.astimezone(ZoneInfo(timezone)).date()


class Admission(EventFields):
    event_type: Literal["ADMIT"]
