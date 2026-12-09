from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

Source = Literal["meta_ads", "whatsapp", "website"]


class LeadIn(BaseModel):
    """Lead as it arrives from any channel."""
    name: str = Field(min_length=1, max_length=120)
    phone: str
    source: Source
    budget_lakh: Optional[float] = Field(default=None, ge=0)
    city: Optional[str] = None
    message: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def normalise_phone(cls, v: str) -> str:
        digits = "".join(ch for ch in v if ch.isdigit())
        if len(digits) < 10:
            raise ValueError("phone must have at least 10 digits")
        return digits[-10:]  # keep last 10 digits so +91 / 0 prefixes dedupe correctly


class Lead(LeadIn):
    id: str
    score: int
    assigned_to: str
    created_at: datetime
