"""Request bodies of the STR/SAR API."""
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.config import settings


class ReportCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    case_id: UUID
    narrative: str = Field(min_length=20, max_length=settings.max_report_narrative_chars)


class ReportEdit(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    expected_version: int = Field(gt=0)
    narrative: str = Field(min_length=20, max_length=settings.max_report_narrative_chars)


class ReportAction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    expected_version: int = Field(gt=0)
    reason: str | None = Field(default=None, max_length=2000)
