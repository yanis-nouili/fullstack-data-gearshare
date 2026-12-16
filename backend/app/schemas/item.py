from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal = Field(gt=0)
    disponible: bool = True


class ItemReplace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: str = Field(min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal = Field(gt=0)
    disponible: bool = True


class ItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: str | None = Field(default=None, min_length=3, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal | None = Field(default=None, gt=0)
    disponible: bool | None = None


class OwnerRead(BaseModel):
    """Vue limitee d'un proprietaire, exposee dans la representation d'un item.

    Ne contient jamais email ni password_hash : un utilisateur complet ne doit
    jamais etre expose dans la representation d'une autre ressource.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str


class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    owner: OwnerRead
    titre: str
    description: str | None
    tarif_jour: Decimal
    disponible: bool
    note_moyenne: float | None
    nombre_avis: int
