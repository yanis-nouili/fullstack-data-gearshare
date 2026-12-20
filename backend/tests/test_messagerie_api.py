from fastapi.testclient import TestClient

from app.models.item import Item


def test_ac_14_1_envoyer_un_message_apparait_dans_la_conversation(
    client_bob: TestClient, item_velo: Item
) -> None:
    response = client_bob.post(f"/items/{item_velo.id}/messages", json={"contenu": "Bonjour"})

    assert response.status_code == 201
    assert response.json()["contenu"] == "Bonjour"


def test_ac_14_2_envoyer_sur_son_propre_item_renvoie_403(
    client_alice: TestClient, item_velo: Item
) -> None:
    response = client_alice.post(f"/items/{item_velo.id}/messages", json={"contenu": "Bonjour"})

    assert response.status_code == 403


def test_ac_14_3_envoyer_sans_etre_connecte_renvoie_401(
    client: TestClient, item_velo: Item
) -> None:
    response = client.post(f"/items/{item_velo.id}/messages", json={"contenu": "Bonjour"})

    assert response.status_code == 401


def test_ac_14_4_envoyer_sur_un_item_inexistant_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.post("/items/999999/messages", json={"contenu": "Bonjour"})

    assert response.status_code == 404


def test_ac_14_5_message_vide_renvoie_422(client_bob: TestClient, item_velo: Item) -> None:
    response = client_bob.post(f"/items/{item_velo.id}/messages", json={"contenu": ""})

    assert response.status_code == 422


def test_ac_14_5_message_trop_long_renvoie_422(client_bob: TestClient, item_velo: Item) -> None:
    response = client_bob.post(
        f"/items/{item_velo.id}/messages", json={"contenu": "a" * 2001}
    )

    assert response.status_code == 422


def test_ac_15_1_repondre_ajoute_a_la_suite_de_la_conversation(
    client_bob: TestClient, client_alice: TestClient, item_velo: Item
) -> None:
    premier = client_bob.post(f"/items/{item_velo.id}/messages", json={"contenu": "Bonjour"})
    conversation_id = premier.json()["conversation_id"]

    reponse = client_alice.post(
        f"/conversations/{conversation_id}/messages", json={"contenu": "Salut"}
    )

    assert reponse.status_code == 201
    fil = client_bob.get(f"/conversations/{conversation_id}/messages")
    assert [m["contenu"] for m in fil.json()] == ["Bonjour", "Salut"]


def test_ac_15_2_tiers_sans_lien_ne_peut_pas_lire_la_conversation(
    client_bob: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    message = client_bob.post(f"/items/{item_velo.id}/messages", json={"contenu": "Bonjour"})
    conversation_id = message.json()["conversation_id"]

    response = client_carol.get(f"/conversations/{conversation_id}/messages")

    assert response.status_code == 403


def test_ac_15_2_tiers_sans_lien_ne_peut_pas_repondre(
    client_bob: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    message = client_bob.post(f"/items/{item_velo.id}/messages", json={"contenu": "Bonjour"})
    conversation_id = message.json()["conversation_id"]

    response = client_carol.post(
        f"/conversations/{conversation_id}/messages", json={"contenu": "?"}
    )

    assert response.status_code == 403


def test_ac_16_1_mes_conversations_affiche_objet_et_interlocuteur(
    client_bob: TestClient, item_velo: Item
) -> None:
    client_bob.post(f"/items/{item_velo.id}/messages", json={"contenu": "Bonjour"})

    response = client_bob.get("/conversations")

    assert response.status_code == 200
    conversation = response.json()[0]
    assert conversation["item_titre"] == item_velo.titre
    assert conversation["autre_participant"]["display_name"] == "Alice"


def test_messages_non_lus_decompte_puis_retombe_a_zero_apres_lecture(
    client_bob: TestClient, client_alice: TestClient, item_velo: Item
) -> None:
    message = client_bob.post(f"/items/{item_velo.id}/messages", json={"contenu": "Bonjour"})
    conversation_id = message.json()["conversation_id"]

    reponse_alice = client_alice.get("/conversations")
    assert reponse_alice.json()[0]["non_lus"] == 1

    client_alice.get(f"/conversations/{conversation_id}/messages")

    reponse_alice_apres = client_alice.get("/conversations")
    assert reponse_alice_apres.json()[0]["non_lus"] == 0


def test_ac_16_2_sans_conversation_renvoie_liste_vide(client_carol: TestClient) -> None:
    response = client_carol.get("/conversations")

    assert response.status_code == 200
    assert response.json() == []


def test_ac_16_4_conversation_d_un_tiers_est_invisible(
    client_bob: TestClient, client_carol: TestClient, item_velo: Item
) -> None:
    client_bob.post(f"/items/{item_velo.id}/messages", json={"contenu": "Bonjour"})

    response = client_carol.get("/conversations")

    assert response.status_code == 200
    assert response.json() == []
