from fastapi import APIRouter, Path, Query

from app.api.deps import ReservationServiceDep
from app.schemas.reservation import ReservationCancel, ReservationCreate, ReservationRead

router = APIRouter(prefix="/reservations", tags=["reservations"])


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(
    payload: ReservationCreate, service: ReservationServiceDep
) -> ReservationRead:
    return service.creer(
        item_id=payload.item_id,
        borrower_id=payload.borrower_id,
        debut=payload.date_debut,
        fin=payload.date_fin,
    )


@router.get("", response_model=list[ReservationRead])
def list_reservations(
    service: ReservationServiceDep,
    item_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[ReservationRead]:
    return service.list(skip=skip, limit=limit, item_id=item_id)


@router.get("/{reservation_id}", response_model=ReservationRead)
def get_reservation(
    service: ReservationServiceDep, reservation_id: int = Path(ge=1)
) -> ReservationRead:
    return service.get(reservation_id)


@router.patch("/{reservation_id}", response_model=ReservationRead)
def cancel_reservation(
    payload: ReservationCancel,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> ReservationRead:
    del payload
    return service.annuler(reservation_id)
