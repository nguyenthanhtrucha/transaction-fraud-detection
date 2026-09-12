"""Request bodies of the case investigation API."""
from typing import Literal

from pydantic import BaseModel


class CaseTransition(BaseModel):
    status: Literal["INVESTIGATING", "PENDING_APPROVAL", "CLOSED"]
    conclusion: Literal["CONFIRMED_FRAUD", "CONFIRMED_AML", "FALSE_POSITIVE", "INCONCLUSIVE"] | None = None
