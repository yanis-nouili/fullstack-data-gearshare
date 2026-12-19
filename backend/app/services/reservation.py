import builtins
from datetime import date

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository

STATUTS_PAR_DEFAUT = ["active", "terminee"]


class ReservationService:
    def __init__(
        self, reservations: ReservationRepository, items: ItemRepository, avis: AvisRepository
    ) -> None:
        self.reservations = reservations
        self.items = items
        self.avis = avis

    def _avec_reputation_emprunteur(self, reservation: Reservation) -> Reservation:
        (
            reservation.emprunteur_note_moyenne,
            reservation.emprunteur_nombre_avis,
        ) = self.avis.stats_for_emprunteur(reservation.borrower_id)
        return reservation

    def _avec_item_titre(self, reservation: Reservation) -> Reservation:
        reservation.item_titre = reservation.item.titre
        reservation.emprunteur_display_name = reservation.borrower.display_name
        return reservation

    def creer(
        self, *, item_id: int, borrower_id: int, debut: date, fin: date
    ) -> Reservation:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        if item.owner_id == borrower_id:
            raise AccesRefuse("Vous ne pouvez pas reserver votre propre materiel")
        if not item.disponible:
            raise ConflitMetier("Ce materiel n'est pas disponible")
        if self.reservations.find_chevauchements(item_id, debut, fin):
            raise ConflitMetier("Ce creneau est deja reserve")

        reservation = self.reservations.add(
            Reservation(
                item_id=item_id,
                borrower_id=borrower_id,
                date_debut=debut,
                date_fin=fin,
                statut="active",
            )
        )
        return self._avec_reputation_emprunteur(reservation)

    def get(self, reservation_id: int) -> Reservation:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Reservation {reservation_id} introuvable")
        return self._avec_reputation_emprunteur(reservation)

    def list(
        self, *, skip: int = 0, limit: int = 20, item_id: int | None = None
    ) -> list[Reservation]:
        reservations = self.reservations.list(skip=skip, limit=limit, item_id=item_id)
        return [self._avec_reputation_emprunteur(r) for r in reservations]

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

    def mes_reservations(
        self, *, user_id: int, statut: str | None = None
    ) -> tuple[builtins.list[Reservation], builtins.list[Reservation]]:
        statuts = [statut] if statut is not None else STATUTS_PAR_DEFAUT
        emprunts = [
            self._avec_item_titre(self._avec_reputation_emprunteur(r))
            for r in self.reservations.list_emprunts(user_id, statuts=statuts)
        ]
        prets = [
            self._avec_item_titre(self._avec_reputation_emprunteur(r))
            for r in self.reservations.list_prets(user_id, statuts=statuts)
        ]
        return emprunts, prets
