from datetime import date
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


def _reponse_succes(retour: str | None, item_id: int) -> Response:
    if retour == "mes-reservations":
        return RedirectResponse("/mes-reservations", status_code=303)
    return RedirectResponse(f"/items/{item_id}", status_code=303)


def _reponse_erreur(
    request: Request,
    token: str | None,
    item_id: int,
    retour: str | None,
    erreur: str,
    status_code: int,
) -> Response:
    if retour == "mes-reservations":
        donnees = api_client.get_mes_reservations(token)
        return templates.TemplateResponse(
            request,
            "reservations/mes_reservations.html",
            {"emprunts": donnees["emprunts"], "prets": donnees["prets"], "erreur": erreur},
            status_code=status_code,
        )
    item = api_client.get_item(item_id)
    reservations = api_client.list_reservations(token, item_id)
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {"item": item, "reservations": reservations, "erreur": erreur},
        status_code=status_code,
    )


@router.get("/mes-reservations", response_class=HTMLResponse)
def mes_reservations_page(
    request: Request, token: Token, statut: str | None = None
) -> HTMLResponse:
    donnees = api_client.get_mes_reservations(token, statut=statut)
    return templates.TemplateResponse(
        request,
        "reservations/mes_reservations.html",
        {"emprunts": donnees["emprunts"], "prets": donnees["prets"], "statut": statut},
    )


@router.post("/items/{item_id}/reservations")
def reserver(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
) -> Response:
    try:
        api_client.create_reservation(token, item_id, date_debut, date_fin)
    except ApiError as exc:
        if exc.status_code not in (422, 409):
            raise
        item = api_client.get_item(item_id)
        reservations = api_client.list_reservations(token, item_id)
        if exc.status_code == 409:
            erreur = exc.messages()[0] if exc.messages() else "Ce creneau n'est pas disponible."
        else:
            messages = exc.messages()
            erreur = messages[0] if messages else "Dates invalides."
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                "item": item,
                "reservations": reservations,
                "erreur": erreur,
                "saisie": {"date_debut": date_debut, "date_fin": date_fin},
            },
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?reservation=ok", status_code=303)


@router.post("/reservations/{reservation_id}")
def annuler_reservation(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    retour: Annotated[str | None, Form()] = None,
) -> Response:
    try:
        api_client.cancel_reservation(token, reservation_id)
    except ApiError as exc:
        if exc.status_code != 409:
            raise
        return _reponse_erreur(
            request, token, item_id, retour, "Cette reservation est deja annulee.", 409
        )
    return _reponse_succes(retour, item_id)


@router.post("/reservations/{reservation_id}/cloturer")
def cloturer_reservation(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    retour: Annotated[str | None, Form()] = None,
) -> Response:
    try:
        api_client.close_reservation(token, reservation_id)
    except ApiError as exc:
        if exc.status_code != 409:
            raise
        return _reponse_erreur(
            request, token, item_id, retour, "Cette reservation n'est pas active.", 409
        )
    return _reponse_succes(retour, item_id)


@router.post("/reservations/{reservation_id}/avis")
def laisser_avis(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    note: Annotated[int, Form()],
    commentaire: Annotated[str, Form()] = "",
    retour: Annotated[str | None, Form()] = None,
) -> Response:
    try:
        api_client.create_avis(token, reservation_id, note, commentaire or None)
    except ApiError as exc:
        if exc.status_code not in (409, 422):
            raise
        messages = exc.messages()
        erreur = messages[0] if messages else "Impossible de laisser cet avis."
        return _reponse_erreur(request, token, item_id, retour, erreur, exc.status_code)
    if retour == "mes-reservations":
        return RedirectResponse("/mes-reservations", status_code=303)
    return RedirectResponse(f"/items/{item_id}?avis=ok", status_code=303)
