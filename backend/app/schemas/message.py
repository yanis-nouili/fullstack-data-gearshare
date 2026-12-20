from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contenu: str = Field(min_length=1, max_length=2000)


class AuteurRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    auteur_id: int
    auteur: AuteurRead
    contenu: str
    created_at: datetime


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    item_titre: str
    autre_participant: AuteurRead
    non_lus: int
