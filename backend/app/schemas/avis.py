from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AvisCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: int = Field(ge=1, le=5)
    commentaire: str | None = Field(default=None, max_length=1000)


class AvisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reservation_id: int
    role: str
    note: int
    commentaire: str | None
    created_at: datetime
