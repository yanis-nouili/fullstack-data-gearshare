import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    """Client de test de l'API.

    items et reservations vivent desormais en base PostgreSQL (seance 4 TP2) : il n'y a
    plus de stockage en memoire a reinitialiser ici. Les tests de contrat de la seance 2
    sur ces deux ressources sont marques skip (voir test_items.py, test_reservations.py) ;
    les reecrire sur une base de test avec transaction annulee est le premier chantier de
    la seance 5 (indique explicitement par le TP de la seance 4).
    """
    return TestClient(app)
