"""Request bodies of the watchlist administration API."""
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

EntityType = Literal["ACCOUNT", "DEVICE", "IP", "COUNTRY", "CUSTOMER"]
Source = Literal["FATF", "SBV", "LAW_ENFORCEMENT", "INTERNAL"]


class WatchlistCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    entity_type: EntityType
    entity_value: str = Field(min_length=1, max_length=255)
    source: Source = "INTERNAL"
    reason: str = Field(min_length=5, max_length=2000)
    effective_from: AwareDatetime | None = None
    expires_at: AwareDatetime | None = None


class WatchlistUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    is_active: bool | None = None
    reason: str = Field(min_length=5, max_length=2000)
    expires_at: AwareDatetime | None = None
