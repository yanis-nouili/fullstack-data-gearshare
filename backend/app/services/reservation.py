from datetime import date

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository


class ReservationService:
    def __init__(self, reservations: ReservationRepository, items: ItemRepository) -> None:
        self.reservations = reservations
        self.items = items

    def creer(
        self, *, item_id: int, borrower_id: int, debut: date, fin: date
    ) -> Reservation:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        if not item.disponible:
            raise ConflitMetier("Ce materiel n'est pas disponible")
        if self.reservations.find_chevauchements(item_id, debut, fin):
            raise ConflitMetier("Ce creneau est deja reserve")

        return self.reservations.add(
            Reservation(
                item_id=item_id,
                borrower_id=borrower_id,
                date_debut=debut,
                date_fin=fin,
                statut="active",
            )
        )

    def get(self, reservation_id: int) -> Reservation:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Reservation {reservation_id} introuvable")
        return reservation

    def list(
        self, *, skip: int = 0, limit: int = 20, item_id: int | None = None
    ) -> list[Reservation]:
        return self.reservations.list(skip=skip, limit=limit, item_id=item_id)

    def cloturer(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.get(reservation_id)
        item = self.items.get(reservation.item_id)
        if item is None or item.owner_id != current_user_id:
            raise AccesRefuse("Vous n'etes pas le proprietaire de ce materiel")
        if reservation.statut != "active":
            raise ConflitMetier(f"Reservation {reservation_id} n'est pas active")
        reservation.statut = "terminee"
        return reservation

    def annuler(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.get(reservation_id)
        item = self.items.get(reservation.item_id)
        est_emprunteur = reservation.borrower_id == current_user_id
        est_proprietaire = item is not None and item.owner_id == current_user_id
        if not est_emprunteur and not est_proprietaire:
            raise AccesRefuse("Vous ne pouvez pas annuler cette reservation")
        if reservation.statut != "active":
            raise ConflitMetier(f"Reservation {reservation_id} deja annulee")
        reservation.statut = "annulee"
        return reservation
