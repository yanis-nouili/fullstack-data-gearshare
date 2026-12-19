from pathlib import Path

from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from app.api_client import ApiError, api_client
from app.auth import COOKIE_JETON

BASE_DIR = Path(__file__).parent


def _inject_current_user(request: Request) -> dict:
    token = request.cookies.get(COOKIE_JETON)
    current_user = None
    if token:
        try:
            current_user = api_client.get_current_user(token)
        except ApiError:
            current_user = None
    return {"current_user": current_user}


templates = Jinja2Templates(
    directory=BASE_DIR / "templates", context_processors=[_inject_current_user]
)
