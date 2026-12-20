import os
from datetime import date
from typing import Any

import httpx


class ApiError(Exception):
    """Erreur renvoyee par le backend, ou backend injoignable."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    def messages(self) -> list[str]:
        if isinstance(self.detail, str):
            return [self.detail]
        if isinstance(self.detail, list):
            result = []
            for erreur in self.detail:
                loc = erreur.get("loc", [])
                champ = loc[-1] if loc else None
                msg = erreur.get("msg", "erreur de validation")
                if champ and champ != "body":
                    result.append(f"{champ} : {msg}")
                else:
                    result.append(msg)
            return result
        return ["Une erreur est survenue."]


class ApiClient:
    """Porte d'entree unique du frontend vers l'API du backend."""

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def _send(
        self, method: str, url: str, *, token: str | None = None, **kwargs: Any
    ) -> Any:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            response = self._http.request(method, url, headers=headers, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(503, "Le service est momentanement indisponible.") from exc
        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise ApiError(response.status_code, detail)
        return response.json() if response.content else None

    def login(self, email: str, password: str) -> dict[str, Any]:
        return self._send(
            "POST", "/auth/login", data={"username": email, "password": password}
        )

    def register(self, email: str, password: str, display_name: str) -> dict[str, Any]:
        return self._send(
            "POST",
            "/auth/register",
            json={"email": email, "password": password, "display_name": display_name},
        )

    def get_current_user(self, token: str | None) -> dict[str, Any]:
        return self._send("GET", "/auth/me", token=token)

    def list_items(
        self, limit: int = 20, *, q: str | None = None, disponible: bool | None = None
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": limit}
        if q:
            params["q"] = q
        if disponible is not None:
            params["disponible"] = disponible
        return self._send("GET", "/items", params=params)

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}")

    def create_item(self, token: str | None, payload: dict[str, Any]) -> dict[str, Any]:
        return self._send("POST", "/items", token=token, json=payload)

    def list_reservations(
        self, token: str | None, item_id: int
    ) -> list[dict[str, Any]]:
        return self._send("GET", "/reservations", token=token, params={"item_id": item_id})

    def create_reservation(
        self, token: str | None, item_id: int, date_debut: date, date_fin: date
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            "/reservations",
            token=token,
            json={
                "item_id": item_id,
                "date_debut": date_debut.isoformat(),
                "date_fin": date_fin.isoformat(),
            },
        )

    def get_mes_reservations(
        self, token: str | None, *, statut: str | None = None
    ) -> dict[str, Any]:
        params = {"statut": statut} if statut else {}
        return self._send("GET", "/reservations/mes-reservations", token=token, params=params)

    def cancel_reservation(self, token: str | None, reservation_id: int) -> dict[str, Any]:
        return self._send(
            "PATCH",
            f"/reservations/{reservation_id}",
            token=token,
            json={"statut": "annulee"},
        )

    def close_reservation(self, token: str | None, reservation_id: int) -> dict[str, Any]:
        return self._send("POST", f"/reservations/{reservation_id}/cloturer", token=token)

    def list_favoris(self, token: str | None) -> list[dict[str, Any]]:
        return self._send("GET", "/favoris", token=token)

    def add_favori(self, token: str | None, item_id: int) -> None:
        self._send("POST", f"/items/{item_id}/favori", token=token)

    def remove_favori(self, token: str | None, item_id: int) -> None:
        self._send("DELETE", f"/items/{item_id}/favori", token=token)

    def send_item_message(
        self, token: str | None, item_id: int, contenu: str
    ) -> dict[str, Any]:
        return self._send(
            "POST", f"/items/{item_id}/messages", token=token, json={"contenu": contenu}
        )

    def list_conversations(self, token: str | None) -> list[dict[str, Any]]:
        return self._send("GET", "/conversations", token=token)

    def compter_messages_non_lus(self, token: str | None) -> int:
        return sum(c["non_lus"] for c in self.list_conversations(token))

    def get_conversation_messages(
        self, token: str | None, conversation_id: int
    ) -> list[dict[str, Any]]:
        return self._send("GET", f"/conversations/{conversation_id}/messages", token=token)

    def reply_conversation(
        self, token: str | None, conversation_id: int, contenu: str
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/conversations/{conversation_id}/messages",
            token=token,
            json={"contenu": contenu},
        )

    def create_avis(
        self, token: str | None, reservation_id: int, note: int, commentaire: str | None
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/avis",
            token=token,
            json={"note": note, "commentaire": commentaire},
        )


api_client = ApiClient(base_url=os.environ["API_BASE_URL"])
