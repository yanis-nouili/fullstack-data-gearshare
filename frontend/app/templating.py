from datetime import datetime
from pathlib import Path

from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from app.api_client import ApiError, api_client
from app.auth import COOKIE_JETON

BASE_DIR = Path(__file__).parent


def format_datetime(valeur: str) -> str:
    return datetime.fromisoformat(valeur.replace("Z", "+00:00")).strftime("%d/%m/%Y %H:%M")


def _inject_current_user(request: Request) -> dict:
    token = request.cookies.get(COOKIE_JETON)
    current_user = None
    messages_non_lus = 0
    if token:
        try:
            current_user = api_client.get_current_user(token)
        except ApiError:
            current_user = None
        if current_user is not None:
            try:
                messages_non_lus = api_client.compter_messages_non_lus(token)
            except ApiError:
                messages_non_lus = 0
    return {"current_user": current_user, "messages_non_lus": messages_non_lus}


templates = Jinja2Templates(
    directory=BASE_DIR / "templates", context_processors=[_inject_current_user]
)
templates.env.filters["date_fr"] = format_datetime
