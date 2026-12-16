from fastapi.testclient import TestClient

from app.models.item import Item


def _reservation_terminee(
    client_borrower: TestClient, client_owner: TestClient, item_id: int, debut: str, fin: str
) -> int:
    creation = client_borrower.post(
        "/reservations", json={"item_id": item_id, "date_debut": debut, "date_fin": fin}
    )
    reservation_id = creation.json()["id"]
    client_owner.post(f"/reservations/{reservation_id}/cloturer")
    return reservation_id


def test_ac_05_1_reputation_emprunteur_affichee(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    # Bob recoit un avis "proprietaire" d'Alice sur une premiere reservation.
    reservation_1 = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2029-01-01", "2029-01-05"
    )
    client_alice.post(f"/reservations/{reservation_1}/avis", json={"note": 3})

    # Bob initie une seconde reservation, qui n'a genere aucun avis elle-meme : sa
    # reputation (attachee a sa personne, pas a cette reservation precise) doit tout de
    # meme apparaitre dessus.
    creation_2 = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2029-02-01", "date_fin": "2029-02-05"},
    )
    reservation_2 = creation_2.json()

    assert reservation_2["emprunteur_note_moyenne"] == 3.0
    assert reservation_2["emprunteur_nombre_avis"] == 1

    reponse_detail = client_alice.get(f"/reservations/{reservation_2['id']}")
    assert reponse_detail.json()["emprunteur_note_moyenne"] == 3.0
    assert reponse_detail.json()["emprunteur_nombre_avis"] == 1


def test_ac_05_2_pas_encore_davis_emprunteur(
    client_bob: TestClient, item_velo: Item
) -> None:
    creation = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2029-03-01", "date_fin": "2029-03-05"},
    )

    body = creation.json()

    assert body["emprunteur_note_moyenne"] is None
    assert body["emprunteur_nombre_avis"] == 0
