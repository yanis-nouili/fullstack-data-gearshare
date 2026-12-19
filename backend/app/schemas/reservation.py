from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ReservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: int = Field(ge=1)
    date_debut: date
    date_fin: date

    @model_validator(mode="after")
    def check_dates(self) -> "ReservationCreate":
        if self.date_fin <= self.date_debut:
            raise ValueError("date_fin doit etre posterieure a date_debut")
        return self


class ReservationCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    statut: Literal["annulee"]


class ReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    borrower_id: int
    date_debut: date
    date_fin: date
    statut: str
    emprunteur_note_moyenne: float | None
    emprunteur_nombre_avis: int


class ReservationMineRead(ReservationRead):
    item_titre: str
    emprunteur_display_name: str


class MesReservationsRead(BaseModel):
    emprunts: list[ReservationMineRead]
    prets: list[ReservationMineRead]
