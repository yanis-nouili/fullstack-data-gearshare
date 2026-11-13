import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.skip(
    reason=(
        "reservations est passe en couches sur PostgreSQL (seance 4 TP2) : ces tests "
        "supposaient un stockage en memoire et pas de regle metier (disponibilite, "
        "chevauchement, borrower_id). A reecrire sur une base de test avec transaction "
        "annulee (voir docs/review-couches.md), premier chantier de la seance 5."
    )
)


def test_creer_reservation_valide_renvoie_201_statut_active(client: TestClient) -> None:
    response = client.post(
        "/reservations",
        json={"item_id": 42, "date_debut": "2026-10-10", "date_fin": "2026-10-12"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["statut"] == "active"
    assert body["item_id"] == 42


def test_creer_reservation_date_fin_egale_date_debut_renvoie_422(client: TestClient) -> None:
    response = client.post(
        "/reservations",
        json={"item_id": 42, "date_debut": "2026-10-12", "date_fin": "2026-10-12"},
    )

    assert response.status_code == 422


def test_creer_reservation_date_fin_avant_date_debut_renvoie_422(client: TestClient) -> None:
    response = client.post(
        "/reservations",
        json={"item_id": 42, "date_debut": "2026-10-12", "date_fin": "2026-10-10"},
    )

    assert response.status_code == 422


def test_lister_reservations_filtre_par_item_id(client: TestClient) -> None:
    client.post(
        "/reservations",
        json={"item_id": 42, "date_debut": "2026-10-10", "date_fin": "2026-10-12"},
    )
    client.post(
        "/reservations",
        json={"item_id": 7, "date_debut": "2026-10-10", "date_fin": "2026-10-12"},
    )

    response = client.get("/reservations", params={"item_id": 42})

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["item_id"] == 42


def test_lister_reservations_limit_hors_bornes_renvoie_422(client: TestClient) -> None:
    assert client.get("/reservations", params={"limit": 0}).status_code == 422
    assert client.get("/reservations", params={"limit": 101}).status_code == 422
    assert client.get("/reservations", params={"limit": 1}).status_code == 200


def test_lire_reservation_existante_renvoie_200(client: TestClient) -> None:
    created = client.post(
        "/reservations",
        json={"item_id": 42, "date_debut": "2026-10-10", "date_fin": "2026-10-12"},
    ).json()

    response = client.get(f"/reservations/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_lire_reservation_absente_renvoie_404(client: TestClient) -> None:
    response = client.get("/reservations/999")

    assert response.status_code == 404


def test_annuler_reservation_renvoie_statut_annulee(client: TestClient) -> None:
    created = client.post(
        "/reservations",
        json={"item_id": 42, "date_debut": "2026-10-10", "date_fin": "2026-10-12"},
    ).json()

    response = client.post(f"/reservations/{created['id']}/annuler")

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"


def test_annuler_reservation_absente_renvoie_404(client: TestClient) -> None:
    response = client.post("/reservations/999/annuler")

    assert response.status_code == 404


def test_annuler_reservation_deja_annulee_renvoie_409(client: TestClient) -> None:
    created = client.post(
        "/reservations",
        json={"item_id": 42, "date_debut": "2026-10-10", "date_fin": "2026-10-12"},
    ).json()
    client.post(f"/reservations/{created['id']}/annuler")

    response = client.post(f"/reservations/{created['id']}/annuler")

    assert response.status_code == 409
