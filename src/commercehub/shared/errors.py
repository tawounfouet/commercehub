"""Erreurs de domaine communes, traduites en réponses HTTP par ``entrypoints``.

Une erreur de domaine porte un ``code`` stable (en anglais, pour les programmes) et le statut
HTTP qui lui correspond (docs/interfaces.md, section 9). Le domaine ne connaît pas FastAPI :
la traduction en Problem Details (RFC 9457) est faite dans ``entrypoints/problems.py``.
"""

from typing import ClassVar


class DomainError(Exception):
    """Base des erreurs de domaine exposables par l'API."""

    code: ClassVar[str] = "DOMAIN_ERROR"
    status: ClassVar[int] = 400
    title: ClassVar[str] = "Requête refusée"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NotFound(DomainError):
    """Ressource inconnue, ou invisible pour l'appelant (un brouillon pour la vitrine)."""

    code = "NOT_FOUND"
    status = 404
    title = "Ressource introuvable"


class InvalidRequest(DomainError):
    """Paramètre bien typé mais inutilisable (curseur de pagination illisible...)."""

    code = "VALIDATION_ERROR"
    status = 422
    title = "Requête invalide"

    def __init__(self, detail: str, *, field: str | None = None) -> None:
        super().__init__(detail)
        self.field = field
