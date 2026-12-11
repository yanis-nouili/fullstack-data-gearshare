class DomainError(Exception):
    """Exception metier de base. Ne connait jamais HTTP."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class RessourceIntrouvable(DomainError):
    """Un objet demande n'existe pas."""


class ConflitMetier(DomainError):
    """L'action demandee entre en conflit avec l'etat actuel des donnees."""


class AccesRefuse(DomainError):
    """L'utilisateur n'a pas le droit de faire cette action."""


class EmailDejaUtilise(DomainError):
    """Un compte existe deja avec cet email."""
