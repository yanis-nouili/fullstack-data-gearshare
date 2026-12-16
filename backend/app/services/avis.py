from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.avis import Avis
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository


class AvisService:
    def __init__(
        self, avis: AvisRepository, reservations: ReservationRepository, items: ItemRepository
    ) -> None:
        self.avis = avis
        self.reservations = reservations
        self.items = items

    def creer(
        self, reservation_id: int, *, auteur_id: int, note: int, commentaire: str | None
    ) -> Avis:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Reservation {reservation_id} introuvable")

        item = self.items.get(reservation.item_id)
        if item is not None and item.owner_id == auteur_id:
            role = "proprietaire"
        elif reservation.borrower_id == auteur_id:
            role = "emprunteur"
        else:
            raise AccesRefuse("Vous n'etes ni le proprietaire ni l'emprunteur de cette reservation")

        if reservation.statut != "terminee":
            raise ConflitMetier("Cette reservation n'est pas terminee")
        if self.avis.get_by_reservation_and_role(reservation_id, role) is not None:
            raise ConflitMetier("Un avis existe deja pour cette reservation")

        return self.avis.add(
            Avis(
                reservation_id=reservation_id,
                role=role,
                note=note,
                commentaire=commentaire,
            )
        )
