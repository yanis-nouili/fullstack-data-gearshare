import hashlib

from app.core.security import hash_password, verify_password


def test_deux_hachages_du_meme_mot_de_passe_sont_differents() -> None:
    assert hash_password("motdepasse123") != hash_password("motdepasse123")


def test_bon_mot_de_passe_accepte() -> None:
    stored = hash_password("motdepasse123")
    assert verify_password("motdepasse123", stored) is True


def test_mauvais_mot_de_passe_refuse() -> None:
    stored = hash_password("motdepasse123")
    assert verify_password("autre-motdepasse", stored) is False


def test_condensat_malforme_refuse_sans_erreur() -> None:
    assert verify_password("motdepasse123", "x") is False


def test_condensat_avec_un_autre_nombre_d_iterations_reste_verifiable() -> None:
    # Condensat construit avec un cout different de la constante ITERATIONS actuelle,
    # pour verifier qu'il est bien relu depuis la chaine stockee, pas depuis la constante.
    salt = bytes.fromhex("aa" * 16)
    dk = hashlib.pbkdf2_hmac("sha256", b"motdepasse123", salt, 1000)
    stored = f"pbkdf2_sha256$1000${salt.hex()}${dk.hex()}"

    assert verify_password("motdepasse123", stored) is True
