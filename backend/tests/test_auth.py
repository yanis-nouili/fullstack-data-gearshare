import pytest
from fastapi.testclient import TestClient

from app.models.user import User


def test_inscription_valide(client: TestClient) -> None:
    response = client.post(
        "/auth/register",
        json={
            "email": "nouveau@esiee.fr",
            "password": "motdepasse-nouveau",
            "display_name": "Nouveau",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "nouveau@esiee.fr"
    assert "password" not in body
    assert "password_hash" not in body


def test_inscription_email_deja_utilise(client: TestClient, alice: User) -> None:
    response = client.post(
        "/auth/register",
        json={
            "email": alice.email,
            "password": "motdepasse-alice2",
            "display_name": "Alice2",
        },
    )
    assert response.status_code == 409


def test_inscription_email_invalide(client: TestClient) -> None:
    response = client.post(
        "/auth/register",
        json={"email": "pas-un-email", "password": "motdepasse-test", "display_name": "Test"},
    )
    assert response.status_code == 422


def test_inscription_mot_de_passe_trop_court(client: TestClient) -> None:
    response = client.post(
        "/auth/register",
        json={"email": "court@esiee.fr", "password": "court", "display_name": "Test"},
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "credentials",
    [
        {"username": "inconnu@esiee.fr", "password": "nimportequoi"},
        # alice existe (fixture) mais son password_hash='x' est malforme :
        # verify_password renvoie False, exactement comme un mauvais mot de passe.
        {"username": "alice@esiee.fr", "password": "mauvais-mot-de-passe"},
    ],
)
def test_login_echoue_avec_le_meme_message(
    client: TestClient, alice: User, credentials: dict[str, str]
) -> None:
    response = client.post("/auth/login", data=credentials)
    assert response.status_code == 401
    assert response.json() == {"detail": "Email ou mot de passe incorrect"}
    assert response.headers["WWW-Authenticate"] == "Bearer"
