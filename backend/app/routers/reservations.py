from typing import Literal

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import AvisServiceDep, CurrentUser, ReservationServiceDep, get_current_user
from app.schemas.avis import AvisCreate, AvisRead
from app.schemas.reservation import (
    MesReservationsRead,
    ReservationCancel,
    ReservationCreate,
    ReservationRead,
)

router = APIRouter(
    prefix="/reservations", tags=["reservations"], dependencies=[Depends(get_current_user)]
)


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(
    payload: ReservationCreate, current_user: CurrentUser, service: ReservationServiceDep
) -> ReservationRead:
    return service.creer(
        item_id=payload.item_id,
        borrower_id=current_user.id,
        debut=payload.date_debut,
        fin=payload.date_fin,
    )


@router.get("/mes-reservations", response_model=MesReservationsRead)
def mes_reservations(
    current_user: CurrentUser,
    service: ReservationServiceDep,
    statut: Literal["active", "terminee", "annulee"] | None = Query(default=None),
) -> MesReservationsRead:
    emprunts, prets = service.mes_reservations(user_id=current_user.id, statut=statut)
    return MesReservationsRead(emprunts=emprunts, prets=prets)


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


@router.post("/{reservation_id}/cloturer", response_model=ReservationRead)
def close_reservation(
    current_user: CurrentUser,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> ReservationRead:
    return service.cloturer(reservation_id, current_user_id=current_user.id)


@router.patch("/{reservation_id}", response_model=ReservationRead)
def cancel_reservation(
    payload: ReservationCancel,
    current_user: CurrentUser,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> ReservationRead:
    del payload
    return service.annuler(reservation_id, current_user_id=current_user.id)


@router.post("/{reservation_id}/avis", response_model=AvisRead, status_code=201)
def create_avis(
    payload: AvisCreate,
    current_user: CurrentUser,
    service: AvisServiceDep,
    reservation_id: int = Path(ge=1),
) -> AvisRead:
    return service.creer(
        reservation_id,
        auteur_id=current_user.id,
        note=payload.note,
        commentaire=payload.commentaire,
    )
