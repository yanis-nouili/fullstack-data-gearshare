from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.avis import Avis
from app.repositories.avis import AvisRepository
from app.repositories.reservation import ReservationRepository


class AvisService:
    def __init__(self, avis: AvisRepository, reservations: ReservationRepository) -> None:
        self.avis = avis
        self.reservations = reservations

    def creer(
        self, reservation_id: int, *, auteur_id: int, note: int, commentaire: str | None
    ) -> Avis:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Reservation {reservation_id} introuvable")
        if reservation.borrower_id != auteur_id:
            raise AccesRefuse("Seul l'emprunteur peut laisser un avis sur cette reservation")
        if reservation.statut != "terminee":
            raise ConflitMetier("Cette reservation n'est pas terminee")
        if self.avis.get_by_reservation_and_role(reservation_id, "emprunteur") is not None:
            raise ConflitMetier("Un avis existe deja pour cette reservation")

        return self.avis.add(
            Avis(
                reservation_id=reservation_id,
                role="emprunteur",
                note=note,
                commentaire=commentaire,
            )
        )
