"""Pydantic contract for extractor output.

This schema is the boundary between an untrusted model response and the rest
of the system. Anything the model does not state explicitly must arrive as
null; the validators below actively reject filler values like "unknown",
"as advised" or "N/A" rather than letting them masquerade as data.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

InstructionTypeLiteral = Literal[
    "MEDICATION",
    "APPOINTMENT",
    "TEST",
    "REFERRAL",
    "WOUND_CARE",
    "REHABILITATION",
    "DIET",
    "ACTIVITY",
    "GENERAL_CARE",
    "WARNING_SIGN",
]

# Strings a model emits when it does not actually know something. Treated as
# missing data, never as a value.
_NULL_TOKENS = {
    "",
    "-",
    "--",
    "n/a",
    "na",
    "nil",
    "none",
    "null",
    "unknown",
    "not specified",
    "not stated",
    "not mentioned",
    "not applicable",
    "unspecified",
    "as advised",
    "as directed",
    "as per advice",
    "as needed",  # clinically real but never a schedule we can act on
    "tbd",
    "?",
}


def _nullify(value: Any) -> Any:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.lower() in _NULL_TOKENS:
            return None
        return stripped or None
    return value


NullableStr = Annotated[str | None, Field(default=None, max_length=600)]


class SourceEvidence(BaseModel):
    """Where in the document this instruction came from."""

    model_config = ConfigDict(extra="ignore")

    quote: str = Field(min_length=3, max_length=2000)
    section_label: NullableStr = None
    page_number: int | None = Field(default=None, ge=1, le=2000)

    @field_validator("quote")
    @classmethod
    def _clean_quote(cls, v: str) -> str:
        cleaned = " ".join(v.split())
        if not cleaned:
            raise ValueError("Evidence quote cannot be blank.")
        return cleaned

    @field_validator("section_label", mode="before")
    @classmethod
    def _null_section(cls, v: Any) -> Any:
        return _nullify(v)


class MedicationDetail(BaseModel):
    model_config = ConfigDict(extra="ignore")

    drug_name: str = Field(min_length=1, max_length=200)
    dose_text: NullableStr = None
    route: NullableStr = None
    frequency_text: NullableStr = None
    timing_text: NullableStr = None
    duration_text: NullableStr = None
    special_note: NullableStr = None
    is_stop_instruction: bool = False

    @field_validator(
        "dose_text", "route", "frequency_text", "timing_text", "duration_text",
        "special_note", mode="before",
    )
    @classmethod
    def _null_fields(cls, v: Any) -> Any:
        return _nullify(v)

    @field_validator("drug_name")
    @classmethod
    def _clean_name(cls, v: str) -> str:
        cleaned = " ".join(v.split())
        if cleaned.lower() in _NULL_TOKENS:
            raise ValueError("Drug name is not a real value.")
        return cleaned


class AppointmentDetail(BaseModel):
    model_config = ConfigDict(extra="ignore")

    purpose: str = Field(min_length=1, max_length=240)
    specialty_text: NullableStr = None
    clinician_text: NullableStr = None
    location_text: NullableStr = None
    date_text: NullableStr = None
    time_text: NullableStr = None
    is_referral: bool = False

    @field_validator(
        "specialty_text", "clinician_text", "location_text", "date_text", "time_text",
        mode="before",
    )
    @classmethod
    def _null_fields(cls, v: Any) -> Any:
        return _nullify(v)


class TestDetail(BaseModel):
    model_config = ConfigDict(extra="ignore")

    test_name: str = Field(min_length=1, max_length=200)
    preparation_text: NullableStr = None
    date_text: NullableStr = None
    location_text: NullableStr = None

    @field_validator("preparation_text", "date_text", "location_text", mode="before")
    @classmethod
    def _null_fields(cls, v: Any) -> Any:
        return _nullify(v)


class WarningSignDetail(BaseModel):
    model_config = ConfigDict(extra="ignore")

    sign_text: str = Field(min_length=1, max_length=1000)
    action_text: NullableStr = None

    @field_validator("action_text", mode="before")
    @classmethod
    def _null_fields(cls, v: Any) -> Any:
        return _nullify(v)


class CareDetail(BaseModel):
    """Wound care, rehab, diet, activity and other explicitly stated care."""

    model_config = ConfigDict(extra="ignore")

    instruction_text: str = Field(min_length=1, max_length=1000)
    frequency_text: NullableStr = None
    duration_text: NullableStr = None
    date_text: NullableStr = None

    @field_validator("frequency_text", "duration_text", "date_text", mode="before")
    @classmethod
    def _null_fields(cls, v: Any) -> Any:
        return _nullify(v)


class ExtractedItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    instruction_type: InstructionTypeLiteral
    title: str = Field(min_length=1, max_length=240)
    raw_text: str = Field(min_length=1, max_length=4000)
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    evidence: SourceEvidence
    date_text: NullableStr = None

    medication: MedicationDetail | None = None
    appointment: AppointmentDetail | None = None
    test: TestDetail | None = None
    warning_sign: WarningSignDetail | None = None
    care: CareDetail | None = None

    @field_validator("title", "raw_text")
    @classmethod
    def _collapse_ws(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("date_text", mode="before")
    @classmethod
    def _null_date(cls, v: Any) -> Any:
        return _nullify(v)

    @model_validator(mode="after")
    def _detail_matches_type(self) -> "ExtractedItem":
        """A typed item must carry its own detail block and no foreign ones."""
        expected = {
            "MEDICATION": "medication",
            "APPOINTMENT": "appointment",
            "REFERRAL": "appointment",
            "TEST": "test",
            "WARNING_SIGN": "warning_sign",
        }.get(self.instruction_type, "care")

        if getattr(self, expected) is None:
            raise ValueError(
                f"{self.instruction_type} item is missing its '{expected}' detail block."
            )
        for name in ("medication", "appointment", "test", "warning_sign", "care"):
            if name != expected:
                object.__setattr__(self, name, None)
        return self


class DocumentFacts(BaseModel):
    """Header-level facts. Dates are only accepted as written in the document."""

    model_config = ConfigDict(extra="ignore")

    primary_diagnosis_text: NullableStr = None
    admission_date_text: NullableStr = None
    discharge_date_text: NullableStr = None
    attending_clinician_text: NullableStr = None
    department: NullableStr = None

    @field_validator(
        "primary_diagnosis_text", "admission_date_text", "discharge_date_text",
        "attending_clinician_text", "department", mode="before",
    )
    @classmethod
    def _null_fields(cls, v: Any) -> Any:
        return _nullify(v)


class ExtractionResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    document_facts: DocumentFacts = Field(default_factory=DocumentFacts)
    items: list[ExtractedItem] = Field(default_factory=list, max_length=300)

    @property
    def item_count(self) -> int:
        return len(self.items)
