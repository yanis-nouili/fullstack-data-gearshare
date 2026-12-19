from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.favori import Favori
from app.models.item import Item
from app.repositories.avis import AvisRepository
from app.repositories.favori import FavoriRepository
from app.repositories.item import ItemRepository


class FavoriService:
    def __init__(
        self, favoris: FavoriRepository, items: ItemRepository, avis: AvisRepository
    ) -> None:
        self.favoris = favoris
        self.items = items
        self.avis = avis

    def _avec_reputation(self, item: Item) -> Item:
        item.note_moyenne, item.nombre_avis = self.avis.stats_for_item(item.id)
        return item

    def ajouter(self, *, user_id: int, item_id: int) -> Favori:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        if item.owner_id == user_id:
            raise AccesRefuse("Vous ne pouvez pas mettre en favori votre propre materiel")
        if self.favoris.get_by_user_and_item(user_id, item_id) is not None:
            raise ConflitMetier("Cet item est deja dans vos favoris")
        return self.favoris.add(Favori(user_id=user_id, item_id=item_id))

    def retirer(self, *, user_id: int, item_id: int) -> None:
        favori = self.favoris.get_by_user_and_item(user_id, item_id)
        if favori is None:
            raise RessourceIntrouvable(f"Favori pour l'item {item_id} introuvable")
        self.favoris.delete(favori)

    def lister(self, *, user_id: int) -> list[Item]:
        favoris = self.favoris.list_for_user(user_id)
        return [self._avec_reputation(f.item) for f in favoris]
