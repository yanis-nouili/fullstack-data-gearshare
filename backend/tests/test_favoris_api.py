from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.item import Item


def test_ac_09_1_ajouter_un_favori_apparait_dans_la_liste(
    client_bob: TestClient, item_velo: Item
) -> None:
    response = client_bob.post(f"/items/{item_velo.id}/favori")

    assert response.status_code == 201
    liste = client_bob.get("/favoris")
    assert [i["id"] for i in liste.json()] == [item_velo.id]


def test_ac_09_2_ajouter_deux_fois_renvoie_409(client_bob: TestClient, item_velo: Item) -> None:
    client_bob.post(f"/items/{item_velo.id}/favori")

    response = client_bob.post(f"/items/{item_velo.id}/favori")

    assert response.status_code == 409


def test_ac_09_3_ajouter_son_propre_item_renvoie_403(
    client_alice: TestClient, item_velo: Item
) -> None:
    response = client_alice.post(f"/items/{item_velo.id}/favori")

    assert response.status_code == 403


def test_ac_09_4_ajouter_sans_etre_connecte_renvoie_401(
    client: TestClient, item_velo: Item
) -> None:
    response = client.post(f"/items/{item_velo.id}/favori")

    assert response.status_code == 401


def test_ac_09_5_ajouter_un_item_inexistant_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.post("/items/999999/favori")

    assert response.status_code == 404


def test_ac_10_1_retirer_un_favori_ne_l_affiche_plus(
    client_bob: TestClient, item_velo: Item, db: Session
) -> None:
    client_bob.post(f"/items/{item_velo.id}/favori")
    db.flush()

    response = client_bob.delete(f"/items/{item_velo.id}/favori")
    db.flush()

    assert response.status_code == 204
    liste = client_bob.get("/favoris")
    assert liste.json() == []


def test_ac_10_2_retirer_un_favori_absent_renvoie_404(
    client_bob: TestClient, item_velo: Item
) -> None:
    response = client_bob.delete(f"/items/{item_velo.id}/favori")

    assert response.status_code == 404


def test_ac_10_3_retirer_sans_etre_connecte_renvoie_401(
    client: TestClient, item_velo: Item
) -> None:
    response = client.delete(f"/items/{item_velo.id}/favori")

    assert response.status_code == 401


def test_ac_11_1_lister_affiche_titre_tarif_disponibilite_reputation(
    client_bob: TestClient, item_velo: Item
) -> None:
    client_bob.post(f"/items/{item_velo.id}/favori")

    response = client_bob.get("/favoris")

    assert response.status_code == 200
    item = response.json()[0]
    assert item["titre"] == item_velo.titre
    assert "tarif_jour" in item
    assert "disponible" in item
    assert "note_moyenne" in item
    assert "nombre_avis" in item


def test_ac_11_2_lister_sans_aucun_favori_renvoie_liste_vide(client_carol: TestClient) -> None:
    response = client_carol.get("/favoris")

    assert response.status_code == 200
    assert response.json() == []


def test_ac_11_4_lister_n_affiche_jamais_les_favoris_d_un_autre_utilisateur(
    client_bob: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    client_bob.post(f"/items/{item_velo.id}/favori")

    response = client_carol.get("/favoris")

    assert response.status_code == 200
    assert response.json() == []
