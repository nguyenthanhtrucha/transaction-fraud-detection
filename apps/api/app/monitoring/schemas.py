"""Request bodies of the monitoring administration API (scoring configuration, queue)."""
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: Any
    expected_version: int | None = Field(default=None, ge=0)
    reason: str = Field(min_length=5, max_length=2000)


class Redrive(BaseModel):
    model_config = ConfigDict(extra='forbid')
    expected_generation: int = Field(ge=0)
    reason: str = Field(min_length=5, max_length=2000)
