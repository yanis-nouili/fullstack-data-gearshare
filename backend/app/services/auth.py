from app.core.exceptions import EmailDejaUtilise
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository


class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def inscrire(self, *, email: str, password: str, display_name: str) -> User:
        if self.users.get_by_email(email) is not None:
            raise EmailDejaUtilise(f"Un compte existe deja avec l'email {email}")
        user = User(
            email=email,
            password_hash=hash_password(password),
            display_name=display_name,
        )
        return self.users.add(user)

    def authenticate(self, *, email: str, password: str) -> User | None:
        user = self.users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            return None
        return user
