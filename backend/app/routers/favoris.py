from fastapi import APIRouter, Path, Response

from app.api.deps import CurrentUser, FavoriServiceDep
from app.schemas.item import ItemRead

router = APIRouter(tags=["favoris"])


@router.post("/items/{item_id}/favori", status_code=201, response_class=Response)
def ajouter_favori(
    current_user: CurrentUser, service: FavoriServiceDep, item_id: int = Path(ge=1)
) -> None:
    service.ajouter(user_id=current_user.id, item_id=item_id)


@router.delete("/items/{item_id}/favori", status_code=204, response_class=Response)
def retirer_favori(
    current_user: CurrentUser, service: FavoriServiceDep, item_id: int = Path(ge=1)
) -> None:
    service.retirer(user_id=current_user.id, item_id=item_id)


@router.get("/favoris", response_model=list[ItemRead])
def mes_favoris(current_user: CurrentUser, service: FavoriServiceDep) -> list[ItemRead]:
    return service.lister(user_id=current_user.id)
