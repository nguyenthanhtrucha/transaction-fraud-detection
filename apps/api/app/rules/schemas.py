"""Request body of the rule configuration API."""
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class RuleUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    expected_version: int = Field(gt=0)
    parameters: dict
    weight: Decimal = Field(ge=0, le=1, decimal_places=3)
    is_active: bool
    reason: str = Field(min_length=5, max_length=2000)
    source_reference: str | None = Field(default=None, max_length=2000)
