"""Request bodies of the alert triage API."""
from pydantic import BaseModel, Field


class DismissRequest(BaseModel):
    reason: str = Field(..., min_length=5)
