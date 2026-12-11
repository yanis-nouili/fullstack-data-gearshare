from fastapi import APIRouter, Path, Query, Response

from app.api.deps import CurrentUser, ItemServiceDep
from app.schemas.item import ItemCreate, ItemRead, ItemReplace, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


@router.get("", response_model=list[ItemRead])
def list_items(
    service: ItemServiceDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    disponible: bool | None = None,
) -> list[ItemRead]:
    return service.list(skip=skip, limit=limit, q=q, disponible=disponible)


@router.get("/{item_id}", response_model=ItemRead)
def get_item(service: ItemServiceDep, item_id: int = Path(ge=1)) -> ItemRead:
    return service.get(item_id)


@router.post("", response_model=ItemRead, status_code=201)
def create_item(
    payload: ItemCreate, current_user: CurrentUser, service: ItemServiceDep
) -> ItemRead:
    return service.create(owner_id=current_user.id, **payload.model_dump())


@router.put("/{item_id}", response_model=ItemRead)
def replace_item(
    payload: ItemReplace,
    current_user: CurrentUser,
    service: ItemServiceDep,
    item_id: int = Path(ge=1),
) -> ItemRead:
    return service.update(item_id, current_user_id=current_user.id, **payload.model_dump())


@router.patch("/{item_id}", response_model=ItemRead)
def update_item(
    payload: ItemUpdate,
    current_user: CurrentUser,
    service: ItemServiceDep,
    item_id: int = Path(ge=1),
) -> ItemRead:
    return service.update(
        item_id, current_user_id=current_user.id, **payload.model_dump(exclude_unset=True)
    )


@router.delete("/{item_id}", status_code=204, response_class=Response)
def delete_item(
    current_user: CurrentUser, service: ItemServiceDep, item_id: int = Path(ge=1)
) -> None:
    service.delete(item_id, current_user_id=current_user.id)
