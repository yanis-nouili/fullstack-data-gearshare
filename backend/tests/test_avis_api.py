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


def test_ac_02_1_avis_cree_sur_reservation_terminee(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-01-10", "2028-01-15"
    )

    response = client_bob.post(
        f"/reservations/{reservation_id}/avis", json={"note": 4, "commentaire": "Tres bien"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["reservation_id"] == reservation_id
    assert body["note"] == 4


def test_ac_02_2_avis_double_refuse(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-01-20", "2028-01-25"
    )
    client_bob.post(f"/reservations/{reservation_id}/avis", json={"note": 5})

    response = client_bob.post(f"/reservations/{reservation_id}/avis", json={"note": 2})

    assert response.status_code == 409


def test_ac_02_3_avis_refuse_si_pas_emprunteur(
    client_bob: TestClient, client_alice: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    # Depuis la V2 (notation emprunteur), le proprietaire PEUT noter cette reservation
    # (avec le role "proprietaire") - voir test_ac_04_* pour ce cas. Seul un tiers
    # (ni emprunteur, ni proprietaire) reste refuse ici.
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-02-01", "2028-02-05"
    )

    reponse_tiers = client_carol.post(f"/reservations/{reservation_id}/avis", json={"note": 3})

    assert reponse_tiers.status_code == 403


def test_ac_02_4_avis_refuse_si_pret_non_termine(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    creation_active = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2028-03-01", "date_fin": "2028-03-05"},
    )
    reservation_active = creation_active.json()["id"]

    creation_annulee = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2028-03-10", "date_fin": "2028-03-15"},
    )
    reservation_annulee = creation_annulee.json()["id"]
    client_bob.patch(f"/reservations/{reservation_annulee}", json={"statut": "annulee"})

    reponse_active = client_bob.post(f"/reservations/{reservation_active}/avis", json={"note": 3})
    reponse_annulee = client_bob.post(
        f"/reservations/{reservation_annulee}/avis", json={"note": 3}
    )

    assert reponse_active.status_code == 409
    assert reponse_annulee.status_code == 409


def test_ac_02_5_avis_note_hors_intervalle_rejetee(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-04-01", "2028-04-05"
    )

    reponse_trop_basse = client_bob.post(
        f"/reservations/{reservation_id}/avis", json={"note": 0}
    )
    reponse_trop_haute = client_bob.post(
        f"/reservations/{reservation_id}/avis", json={"note": 6}
    )

    assert reponse_trop_basse.status_code == 422
    assert reponse_trop_haute.status_code == 422


def test_ac_02_6_avis_anonyme_refuse(
    client: TestClient, client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-05-01", "2028-05-05"
    )

    response = client.post(f"/reservations/{reservation_id}/avis", json={"note": 3})

    assert response.status_code == 401


def test_ac_02_7_avis_reservation_inexistante(client_bob: TestClient) -> None:
    response = client_bob.post("/reservations/999999/avis", json={"note": 3})

    assert response.status_code == 404


# --- US-04 : le proprietaire note l'emprunteur ---


def test_ac_04_1_avis_proprietaire_cree_sur_reservation_terminee(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-09-01", "2028-09-05"
    )

    response = client_alice.post(
        f"/reservations/{reservation_id}/avis", json={"note": 2, "commentaire": "En retard"}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "proprietaire"
    assert body["note"] == 2


def test_ac_04_2_avis_proprietaire_double_refuse(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-09-10", "2028-09-15"
    )
    client_alice.post(f"/reservations/{reservation_id}/avis", json={"note": 3})

    response = client_alice.post(f"/reservations/{reservation_id}/avis", json={"note": 1})

    assert response.status_code == 409


def test_ac_04_3_avis_proprietaire_refuse_si_pas_proprietaire(
    client_bob: TestClient, client_alice: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-09-20", "2028-09-25"
    )

    response = client_carol.post(f"/reservations/{reservation_id}/avis", json={"note": 3})

    assert response.status_code == 403


def test_ac_04_4_avis_proprietaire_refuse_si_pret_non_termine(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    creation_active = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2028-10-01", "date_fin": "2028-10-05"},
    )
    reservation_active = creation_active.json()["id"]

    creation_annulee = client_bob.post(
        "/reservations",
        json={"item_id": item_velo.id, "date_debut": "2028-10-10", "date_fin": "2028-10-15"},
    )
    reservation_annulee = creation_annulee.json()["id"]
    client_bob.patch(f"/reservations/{reservation_annulee}", json={"statut": "annulee"})

    reponse_active = client_alice.post(
        f"/reservations/{reservation_active}/avis", json={"note": 3}
    )
    reponse_annulee = client_alice.post(
        f"/reservations/{reservation_annulee}/avis", json={"note": 3}
    )

    assert reponse_active.status_code == 409
    assert reponse_annulee.status_code == 409


def test_ac_04_5_avis_proprietaire_note_hors_intervalle_rejetee(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-11-01", "2028-11-05"
    )

    reponse_trop_basse = client_alice.post(
        f"/reservations/{reservation_id}/avis", json={"note": 0}
    )
    reponse_trop_haute = client_alice.post(
        f"/reservations/{reservation_id}/avis", json={"note": 6}
    )

    assert reponse_trop_basse.status_code == 422
    assert reponse_trop_haute.status_code == 422


def test_ac_04_6_avis_proprietaire_anonyme_refuse(
    client: TestClient, client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-11-10", "2028-11-15"
    )

    response = client.post(f"/reservations/{reservation_id}/avis", json={"note": 3})

    assert response.status_code == 401


def test_ac_04_7_avis_proprietaire_reservation_inexistante(client_alice: TestClient) -> None:
    response = client_alice.post("/reservations/999999/avis", json={"note": 3})

    assert response.status_code == 404


def test_ac_04_1_bis_avis_croises_sur_meme_reservation(
    client_alice: TestClient, client_bob: TestClient, item_velo: Item
) -> None:
    reservation_id = _reservation_terminee(
        client_bob, client_alice, item_velo.id, "2028-12-01", "2028-12-05"
    )

    reponse_emprunteur = client_bob.post(
        f"/reservations/{reservation_id}/avis", json={"note": 5}
    )
    reponse_proprietaire = client_alice.post(
        f"/reservations/{reservation_id}/avis", json={"note": 2}
    )

    assert reponse_emprunteur.status_code == 201
    assert reponse_proprietaire.status_code == 201
