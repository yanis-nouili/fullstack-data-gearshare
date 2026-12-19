from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.item import Item


def _reserver(
    client_borrower: TestClient, item_id: int, debut: str, fin: str
) -> int:
    creation = client_borrower.post(
        "/reservations", json={"item_id": item_id, "date_debut": debut, "date_fin": fin}
    )
    return creation.json()["id"]


def test_ac_06_1_mes_emprunts_affiche_mes_reservations_en_tant_qu_emprunteur(
    client_bob: TestClient, client_alice: TestClient, item_velo: Item
) -> None:
    _reserver(client_bob, item_velo.id, "2030-01-01", "2030-01-05")

    response = client_bob.get("/reservations/mes-reservations")

    assert response.status_code == 200
    body = response.json()
    assert len(body["emprunts"]) == 1
    assert body["emprunts"][0]["item_titre"] == item_velo.titre
    assert body["prets"] == []


def test_ac_06_2_mes_prets_affiche_les_reservations_de_mes_objets(
    client_bob: TestClient, client_alice: TestClient, item_velo: Item
) -> None:
    _reserver(client_bob, item_velo.id, "2030-01-01", "2030-01-05")

    response = client_alice.get("/reservations/mes-reservations")

    assert response.status_code == 200
    body = response.json()
    assert body["emprunts"] == []
    assert len(body["prets"]) == 1
    assert body["prets"][0]["emprunteur_display_name"] == "Bob"


def test_ac_06_3_aucune_reservation_renvoie_listes_vides(client_carol: TestClient) -> None:
    response = client_carol.get("/reservations/mes-reservations")

    assert response.status_code == 200
    body = response.json()
    assert body["emprunts"] == []
    assert body["prets"] == []


def test_ac_06_4_anonyme_recoit_401(client: TestClient) -> None:
    response = client.get("/reservations/mes-reservations")

    assert response.status_code == 401


def test_ac_06_5_reservation_d_un_tiers_sans_lien_est_invisible(
    client_bob: TestClient, client_alice: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    _reserver(client_bob, item_velo.id, "2030-01-01", "2030-01-05")

    response = client_carol.get("/reservations/mes-reservations")

    assert response.status_code == 200
    body = response.json()
    assert body["emprunts"] == []
    assert body["prets"] == []


def test_ac_07_1_filtre_statut_restreint_les_deux_sections(
    db: Session, client_bob: TestClient, client_alice: TestClient, item_velo: Item
) -> None:
    active_id = _reserver(client_bob, item_velo.id, "2030-01-01", "2030-01-05")
    terminee_id = _reserver(client_bob, item_velo.id, "2030-02-01", "2030-02-05")
    client_alice.post(f"/reservations/{terminee_id}/cloturer")
    # La session de test n'a pas d'autoflush et n'est jamais commitee entre deux appels
    # HTTP : sans ce flush explicite, la requete SQL filtree ci-dessous verrait encore
    # l'ancien statut en base.
    db.flush()

    response = client_bob.get("/reservations/mes-reservations", params={"statut": "active"})

    body = response.json()
    assert [r["id"] for r in body["emprunts"]] == [active_id]


def test_ac_07_2_sans_filtre_les_annulees_sont_masquees(
    db: Session, client_bob: TestClient, client_alice: TestClient, item_velo: Item
) -> None:
    reservation_id = _reserver(client_bob, item_velo.id, "2030-01-01", "2030-01-05")
    client_bob.patch(f"/reservations/{reservation_id}", json={"statut": "annulee"})
    db.flush()

    response = client_bob.get("/reservations/mes-reservations")

    assert response.json()["emprunts"] == []


def test_ac_07_3_filtre_sans_resultat_renvoie_liste_vide(client_bob: TestClient) -> None:
    response = client_bob.get("/reservations/mes-reservations", params={"statut": "annulee"})

    assert response.json()["emprunts"] == []


def test_statut_invalide_renvoie_422(client_bob: TestClient) -> None:
    response = client_bob.get("/reservations/mes-reservations", params={"statut": "en_cours"})

    assert response.status_code == 422


def test_route_mes_reservations_n_est_pas_capturee_par_reservation_id(
    client_bob: TestClient,
) -> None:
    response = client_bob.get("/reservations/mes-reservations")

    assert response.status_code == 200
    assert response.json() == {"emprunts": [], "prets": []}
