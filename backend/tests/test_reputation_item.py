from fastapi.testclient import TestClient

from app.models.item import Item


def _creer_avis(
    client_borrower: TestClient, client_owner: TestClient, item_id: int, debut: str, fin: str,
    note: int,
) -> None:
    creation = client_borrower.post(
        "/reservations", json={"item_id": item_id, "date_debut": debut, "date_fin": fin}
    )
    reservation_id = creation.json()["id"]
    client_owner.post(f"/reservations/{reservation_id}/cloturer")
    client_borrower.post(f"/reservations/{reservation_id}/avis", json={"note": note})


def test_ac_03_1_moyenne_et_nombre_avis_affiches(
    client_alice: TestClient, client_bob: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    _creer_avis(client_bob, client_alice, item_velo.id, "2028-06-01", "2028-06-05", 4)
    _creer_avis(client_carol, client_alice, item_velo.id, "2028-06-10", "2028-06-15", 2)

    response = client_alice.get(f"/items/{item_velo.id}")

    assert response.status_code == 200
    body = response.json()
    assert body["note_moyenne"] == 3.0
    assert body["nombre_avis"] == 2


def test_ac_03_2_pas_encore_davis(client_alice: TestClient, item_velo: Item) -> None:
    response = client_alice.get(f"/items/{item_velo.id}")

    assert response.status_code == 200
    body = response.json()
    assert body["note_moyenne"] is None
    assert body["nombre_avis"] == 0
