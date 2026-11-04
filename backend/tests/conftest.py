from collections.abc import Iterator
from dataclasses import dataclass, fields
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import reservations


@dataclass
class Storage:
    """Poignée sur l'état en mémoire de l'API, réservée aux tests.

    items est passé en couches (séance 4 TP2) et vit désormais en base PostgreSQL :
    il n'y a plus de FAKE_DB à réinitialiser ici pour cette ressource.
    reservations n'est pas encore migré (étape 7) et reste en mémoire.
    """

    reservations: dict[int, dict[str, Any]]

    def reset_all(self) -> None:
        for field in fields(self):
            getattr(self, field.name).clear()


@pytest.fixture
def storage() -> Iterator[Storage]:
    storage = Storage(reservations=reservations.RESERVATIONS_DB)
    storage.reset_all()
    yield storage
    storage.reset_all()


@pytest.fixture
def client(storage: Storage) -> TestClient:
    return TestClient(app)


@pytest.fixture
def item_velo(client: TestClient) -> dict[str, Any]:
    """Un item déjà créé, renvoyé tel que l'API l'expose."""
    response = client.post(
        "/items",
        json={"titre": "Vélo de ville", "description": "Trois vitesses", "tarif_jour": 8.5},
    )
    assert response.status_code == 201
    return response.json()
