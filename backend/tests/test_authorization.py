from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse
from app.models.item import Item
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.services.item import ItemService
from app.services.reservation import ReservationService


# --- Lister/consulter : public ---


def test_lister_items_est_public(client: TestClient) -> None:
    response = client.get("/items")
    assert response.status_code == 200


def test_consulter_item_est_public(client: TestClient, item_velo: Item) -> None:
    response = client.get(f"/items/{item_velo.id}")
    assert response.status_code == 200


# --- Publier un item : authentifie uniquement ---


def test_anonyme_ne_peut_pas_creer_item(client: TestClient) -> None:
    response = client.post("/items", json={"titre": "Velo", "tarif_jour": 8.5})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_authentifie_peut_creer_item(client_alice: TestClient) -> None:
    response = client_alice.post("/items", json={"titre": "Velo", "tarif_jour": 8.5})
    assert response.status_code == 201
    assert response.json()["titre"] == "Velo"


# --- Modifier/supprimer un item : proprietaire uniquement ---


def test_anonyme_ne_peut_pas_supprimer_item(client: TestClient, item_velo: Item) -> None:
    response = client.delete(f"/items/{item_velo.id}")
    assert response.status_code == 401


def test_proprietaire_peut_supprimer_item(client_alice: TestClient, item_velo: Item) -> None:
    response = client_alice.delete(f"/items/{item_velo.id}")
    assert response.status_code == 204


def test_autre_ne_peut_pas_supprimer_item(client_bob: TestClient, item_velo: Item) -> None:
    response = client_bob.delete(f"/items/{item_velo.id}")
    assert response.status_code == 403


def test_anonyme_ne_peut_pas_modifier_item(client: TestClient, item_velo: Item) -> None:
    response = client.patch(f"/items/{item_velo.id}", json={"titre": "Velo electrique"})
    assert response.status_code == 401


def test_proprietaire_peut_modifier_item(client_alice: TestClient, item_velo: Item) -> None:
    response = client_alice.patch(f"/items/{item_velo.id}", json={"titre": "Velo electrique"})
    assert response.status_code == 200


def test_autre_ne_peut_pas_modifier_item(client_bob: TestClient, item_velo: Item) -> None:
    response = client_bob.patch(f"/items/{item_velo.id}", json={"titre": "Velo electrique"})
    assert response.status_code == 403


# --- Reserver : authentifie uniquement ---


def test_anonyme_ne_peut_pas_reserver(client: TestClient, item_velo: Item) -> None:
    response = client.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2027-01-10", "date_fin": "2027-01-15"},
    )
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_authentifie_peut_reserver(client_bob: TestClient, item_velo: Item) -> None:
    response = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2027-01-10", "date_fin": "2027-01-15"},
    )
    assert response.status_code == 201


def test_proprietaire_ne_peut_pas_reserver_son_propre_item(
    client_alice: TestClient, item_velo: Item
) -> None:
    response = client_alice.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2027-01-10", "date_fin": "2027-01-15"},
    )
    assert response.status_code == 403


# --- Annuler une reservation : emprunteur ou proprietaire de l'item ---


def test_anonyme_ne_peut_pas_annuler(client: TestClient, client_bob: TestClient, item_velo: Item) -> None:
    creation = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2027-02-10", "date_fin": "2027-02-15"},
    )
    reservation_id = creation.json()["id"]

    response = client.patch(f"/reservations/{reservation_id}", json={"statut": "annulee"})
    assert response.status_code == 401


def test_emprunteur_peut_annuler(client_bob: TestClient, item_velo: Item) -> None:
    creation = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2027-03-10", "date_fin": "2027-03-15"},
    )
    reservation_id = creation.json()["id"]

    response = client_bob.patch(f"/reservations/{reservation_id}", json={"statut": "annulee"})
    assert response.status_code == 200


def test_proprietaire_de_l_item_peut_annuler(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    creation = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2027-04-10", "date_fin": "2027-04-15"},
    )
    reservation_id = creation.json()["id"]

    response = client_alice.patch(f"/reservations/{reservation_id}", json={"statut": "annulee"})
    assert response.status_code == 200


def test_tiers_ne_peut_pas_annuler(
    client_bob: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    creation = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2027-05-10", "date_fin": "2027-05-15"},
    )
    reservation_id = creation.json()["id"]

    response = client_carol.patch(f"/reservations/{reservation_id}", json={"statut": "annulee"})
    assert response.status_code == 403


# --- L'identite vient du jeton, jamais du corps ---


def test_owner_id_envoye_dans_le_corps_est_ignore(client_alice: TestClient, bob: User) -> None:
    response = client_alice.post(
        "/items", json={"titre": "Velo", "tarif_jour": 8.5, "owner_id": bob.id}
    )
    assert response.status_code == 422  # extra_forbidden : owner_id n'est meme plus un champ accepte


# --- Regle de propriete testee aussi au niveau service, sans HTTP ---


def test_supprimer_l_item_d_un_autre_leve_acces_refuse(
    db: Session, item_velo: Item, bob: User
) -> None:
    service = ItemService(ItemRepository(db), AvisRepository(db))
    with pytest.raises(AccesRefuse):
        service.delete(item_velo.id, current_user_id=bob.id)


def test_annuler_la_reservation_d_un_tiers_leve_acces_refuse(
    db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    reservation_service = ReservationService(
        ReservationRepository(db), ItemRepository(db), AvisRepository(db)
    )
    reservation = reservation_service.creer(
        item_id=item_velo.id, borrower_id=bob.id, debut=date(2027, 6, 10), fin=date(2027, 6, 15)
    )
    with pytest.raises(AccesRefuse):
        reservation_service.annuler(reservation.id, current_user_id=carol.id)
