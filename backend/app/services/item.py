from decimal import Decimal

from app.core.exceptions import AccesRefuse, RessourceIntrouvable
from app.models.item import Item
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository


class ItemService:
    def __init__(self, items: ItemRepository, avis: AvisRepository) -> None:
        self.items = items
        self.avis = avis

    def _avec_reputation(self, item: Item) -> Item:
        item.note_moyenne, item.nombre_avis = self.avis.stats_for_item(item.id)
        return item

    def get(self, item_id: int) -> Item:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return self._avec_reputation(item)

    def list(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
    ) -> list[Item]:
        items = self.items.list(skip=skip, limit=limit, q=q, disponible=disponible)
        return [self._avec_reputation(item) for item in items]

    def create(
        self,
        *,
        owner_id: int,
        titre: str,
        description: str | None,
        tarif_jour: Decimal,
        disponible: bool,
    ) -> Item:
        item = Item(
            owner_id=owner_id,
            titre=titre,
            description=description,
            tarif_jour=tarif_jour,
            disponible=disponible,
        )
        return self._avec_reputation(self.items.add(item))

    def update(self, item_id: int, *, current_user_id: int, **champs: object) -> Item:
        item = self.get(item_id)
        if item.owner_id != current_user_id:
            raise AccesRefuse("Vous n'etes pas le proprietaire de ce materiel")
        for cle, valeur in champs.items():
            setattr(item, cle, valeur)
        return item

    def delete(self, item_id: int, *, current_user_id: int) -> None:
        item = self.get(item_id)
        if item.owner_id != current_user_id:
            raise AccesRefuse("Vous n'etes pas le proprietaire de ce materiel")
        self.items.delete(item)
