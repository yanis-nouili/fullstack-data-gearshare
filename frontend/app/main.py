from urllib.parse import urlencode

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from app.api_client import ApiError
from app.auth import COOKIE_JETON
from app.routers import auth, favoris, items, messagerie, reservations
from app.templating import BASE_DIR, templates

app = FastAPI(title="GearShare, frontend")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)
app.include_router(favoris.router)
app.include_router(messagerie.router)


@app.get("/")
def accueil() -> RedirectResponse:
    return RedirectResponse("/items")


@app.exception_handler(ApiError)
def api_error_page(request: Request, exc: ApiError) -> Response:
    if exc.status_code == 401:
        cible = "/connexion"
        if request.method == "GET":
            cible += "?" + urlencode({"suivant": request.url.path})
        response = RedirectResponse(cible, status_code=303)
        response.delete_cookie(COOKIE_JETON)
        return response
    messages = {
        404: "Cette page n'existe pas ou plus.",
        403: "Vous n'avez pas le droit de faire cette action.",
        503: "Le service est momentanement indisponible. Reessayez dans un instant.",
    }
    message = messages.get(exc.status_code, "Une erreur est survenue.")
    return templates.TemplateResponse(
        request, "erreur.html", {"message": message}, status_code=exc.status_code
    )
