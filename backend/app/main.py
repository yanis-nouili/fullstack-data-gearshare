from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AccesRefuse,
    ConflitMetier,
    DomainError,
    EmailDejaUtilise,
    RessourceIntrouvable,
)
from app.routers import auth, favoris, items, messagerie, reservations

app = FastAPI(title="GearShare API", version="0.1.0")
app.include_router(auth.router)
app.include_router(items.router)
app.include_router(reservations.router)
app.include_router(favoris.router)
app.include_router(messagerie.router)

STATUS_PAR_EXCEPTION: dict[type[DomainError], int] = {
    RessourceIntrouvable: 404,
    ConflitMetier: 409,
    AccesRefuse: 403,
    EmailDejaUtilise: 409,
}


@app.exception_handler(DomainError)
def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
    status_code = STATUS_PAR_EXCEPTION.get(type(exc), 400)
    return JSONResponse(status_code=status_code, content={"detail": exc.message})


@app.get("/health", tags=["monitoring"])
def health() -> dict[str, str]:
    return {"status": "ok"}
