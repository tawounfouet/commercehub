"""Réponses d'erreur au format Problem Details (RFC 9457), docs/interfaces.md, section 9.

Toutes les erreurs de l'API ont la même forme ``application/problem+json`` avec un ``code``
stable : erreurs de domaine, validation des paramètres, routes inconnues.
"""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from commercehub.shared.errors import DomainError, InvalidRequest

ERROR_DOCS = "https://docs.commercehub.example/errors/"
MEDIA_TYPE = "application/problem+json"

_HTTP_CODES = {
    404: ("NOT_FOUND", "Ressource introuvable"),
    405: ("METHOD_NOT_ALLOWED", "Méthode non autorisée"),
}


def problem(
    request: Request,
    *,
    status: int,
    code: str,
    title: str,
    detail: str,
    errors: list[dict[str, str]] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": ERROR_DOCS + code.lower().replace("_", "-"),
        "title": title,
        "status": status,
        "code": code,
        "detail": detail,
        "instance": request.url.path,
    }
    if errors:
        body["errors"] = errors
    return JSONResponse(body, status_code=status, media_type=MEDIA_TYPE)


def _field(location: tuple[Any, ...]) -> str:
    # ("query", "limit") devient "limit" ;
    # ("body", "lines", 0, "quantity") devient "lines.0.quantity"
    parts = (
        location[1:]
        if location and location[0] in {"query", "path", "body", "header"}
        else location
    )
    return ".".join(str(part) for part in parts) or "requête"


async def domain_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, DomainError)
    field = error.field if isinstance(error, InvalidRequest) else None
    return problem(
        request,
        status=error.status,
        code=error.code,
        title=error.title,
        detail=error.detail,
        errors=[{"field": field, "message": error.detail}] if field else None,
    )


async def validation_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    errors = [{"field": _field(tuple(e["loc"])), "message": e["msg"]} for e in error.errors()]
    return problem(
        request,
        status=422,
        code="VALIDATION_ERROR",
        title="Requête invalide",
        detail="Un ou plusieurs paramètres sont invalides.",
        errors=errors,
    )


async def http_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, HTTPException)
    code, title = _HTTP_CODES.get(error.status_code, ("HTTP_ERROR", "Erreur"))
    detail = "Cette adresse n'existe pas." if error.status_code == 404 else str(error.detail)
    response = problem(request, status=error.status_code, code=code, title=title, detail=detail)
    if error.headers:
        response.headers.update(error.headers)
    return response


def install(app: FastAPI) -> None:
    """Branche les traducteurs d'erreurs sur l'application."""
    app.add_exception_handler(DomainError, domain_error)
    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_exception_handler(HTTPException, http_error)
