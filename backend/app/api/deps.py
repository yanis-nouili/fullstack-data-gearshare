from collections.abc import Generator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User
from app.repositories.avis import AvisRepository
from app.repositories.conversation import ConversationRepository
from app.repositories.favori import FavoriRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.repositories.user import UserRepository
from app.services.auth import AuthService
from app.services.avis import AvisService
from app.services.favori import FavoriService
from app.services.item import ItemService
from app.services.messagerie import MessagerieService
from app.services.reservation import ReservationService


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]


def get_item_service(db: DbSession) -> ItemService:
    return ItemService(ItemRepository(db), AvisRepository(db))


ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]


def get_reservation_service(db: DbSession) -> ReservationService:
    return ReservationService(ReservationRepository(db), ItemRepository(db), AvisRepository(db))


ReservationServiceDep = Annotated[ReservationService, Depends(get_reservation_service)]


def get_avis_service(db: DbSession) -> AvisService:
    return AvisService(AvisRepository(db), ReservationRepository(db), ItemRepository(db))


AvisServiceDep = Annotated[AvisService, Depends(get_avis_service)]


def get_favori_service(db: DbSession) -> FavoriService:
    return FavoriService(FavoriRepository(db), ItemRepository(db), AvisRepository(db))


FavoriServiceDep = Annotated[FavoriService, Depends(get_favori_service)]


def get_messagerie_service(db: DbSession) -> MessagerieService:
    return MessagerieService(ConversationRepository(db), ItemRepository(db))


MessagerieServiceDep = Annotated[MessagerieService, Depends(get_messagerie_service)]


def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(UserRepository(db))


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=401,
    detail="Identifiants invalides",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    try:
        user_id = decode_access_token(token)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise CREDENTIALS_EXCEPTION
    user = UserRepository(db).get(user_id)
    if user is None:
        raise CREDENTIALS_EXCEPTION
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
