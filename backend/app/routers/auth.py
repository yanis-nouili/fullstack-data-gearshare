from fastapi import APIRouter

from app.api.deps import AuthServiceDep
from app.schemas.user import UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=201)
def register(payload: UserCreate, service: AuthServiceDep) -> UserRead:
    return service.inscrire(
        email=payload.email, password=payload.password, display_name=payload.display_name
    )
