from fastapi.testclient import TestClient

from app.models.item import Item


def _creer_reservation(client: TestClient, item_id: int, debut: str, fin: str) -> int:
    response = client.post(
        "/reservations", json={"item_id": item_id, "date_debut": debut, "date_fin": fin}
    )
    return response.json()["id"]


def test_ac_01_1_cloture_passe_terminee(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _creer_reservation(client_bob, item_velo.id, "2027-07-10", "2027-07-15")

    response = client_alice.post(f"/reservations/{reservation_id}/cloturer")

    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"


def test_ac_01_2_cloture_refusee_si_pas_proprietaire(
    client_bob: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    reservation_id = _creer_reservation(client_bob, item_velo.id, "2027-07-20", "2027-07-25")

    reponse_emprunteur = client_bob.post(f"/reservations/{reservation_id}/cloturer")
    reponse_tiers = client_carol.post(f"/reservations/{reservation_id}/cloturer")

    assert reponse_emprunteur.status_code == 403
    assert reponse_tiers.status_code == 403


def test_ac_01_3_cloture_refusee_si_deja_terminee_ou_annulee(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_terminee = _creer_reservation(
        client_bob, item_velo.id, "2027-08-01", "2027-08-05"
    )
    client_alice.post(f"/reservations/{reservation_terminee}/cloturer")

    reservation_annulee = _creer_reservation(
        client_bob, item_velo.id, "2027-08-10", "2027-08-15"
    )
    client_bob.patch(f"/reservations/{reservation_annulee}", json={"statut": "annulee"})

    reponse_deja_terminee = client_alice.post(f"/reservations/{reservation_terminee}/cloturer")
    reponse_deja_annulee = client_alice.post(f"/reservations/{reservation_annulee}/cloturer")

    assert reponse_deja_terminee.status_code == 409
    assert reponse_deja_annulee.status_code == 409


def test_ac_01_4_cloture_anonyme_refusee(
    client: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _creer_reservation(client_bob, item_velo.id, "2027-09-01", "2027-09-05")

    response = client.post(f"/reservations/{reservation_id}/cloturer")

    assert response.status_code == 401


def test_ac_01_5_cloture_reservation_inexistante(client_alice: TestClient) -> None:
    response = client_alice.post("/reservations/999999/cloturer")

    assert response.status_code == 404
