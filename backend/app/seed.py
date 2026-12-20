"""Peuple une base vide avec deux comptes de demo et quelques objets.

Usage : docker compose exec backend python -m app.seed

Idempotent : ne fait rien si le premier compte de demo existe deja.
"""
from app.db.session import SessionLocal
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.repositories.user import UserRepository
from app.services.auth import AuthService

MOT_DE_PASSE_DEMO = "DemoGearShare123"

COMPTES = [
    ("demo.alice@esiee.fr", "Alice (demo)"),
    ("demo.bob@esiee.fr", "Bob (demo)"),
]

OBJETS = [
    ("Velo de ville", "Velo en bon etat, antivol fourni.", 5),
    ("Perceuse visseuse", "Avec deux batteries et une mallette.", 3),
    ("Tente 2 places", "Legere, ideale pour un week-end de randonnee.", 4),
]


def main() -> None:
    db = SessionLocal()
    try:
        users = UserRepository(db)
        if users.get_by_email(COMPTES[0][0]) is not None:
            print("Deja peuple, rien a faire.")
            return

        auth = AuthService(users)
        comptes_crees = [
            auth.inscrire(email=email, password=MOT_DE_PASSE_DEMO, display_name=nom)
            for email, nom in COMPTES
        ]

        items = ItemRepository(db)
        proprietaire = comptes_crees[0]
        for titre, description, tarif_jour in OBJETS:
            items.add(Item(
                titre=titre, description=description, tarif_jour=tarif_jour,
                disponible=True, owner_id=proprietaire.id,
            ))

        db.commit()
        print(f"Cree : {len(COMPTES)} comptes, {len(OBJETS)} objets.")
        print(f"Mot de passe de chaque compte de demo : {MOT_DE_PASSE_DEMO}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
