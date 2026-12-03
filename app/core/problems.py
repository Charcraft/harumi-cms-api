from __future__ import annotations

from typing import Any
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ProblemDetailError(Exception):
    """Excepcion de dominio serializada como RFC 9457 (application/problem+json)."""

    def __init__(
        self,
        status: int,
        title: str,
        detail: str,
        error_type: str = "about:blank",
        extra: dict[str, Any] | None = None,
    ) -> None:
        self.status = status
        self.title = title
        self.detail = detail
        self.error_type = error_type
        self.extra = extra or {}
        super().__init__(detail)


def register_problem_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemDetailError)
    async def problem_handler(request: Request, exc: ProblemDetailError) -> JSONResponse:
        body: dict[str, Any] = {
            "type": exc.error_type,
            "title": exc.title,
            "status": exc.status,
            "detail": exc.detail,
            "instance": str(request.url.path),
            **exc.extra,
        }
        return JSONResponse(
            status_code=exc.status,
            content=body,
            media_type="application/problem+json",
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            {
                "field": ".".join(str(p) for p in err.get("loc", [])),
                "message": err.get("msg", "Valor invalido"),
            }
            for err in exc.errors()
        ]
        body = {
            "type": "https://harumi.dev/problems/validation-error",
            "title": "Error de validacion de esquema",
            "status": 422,
            "detail": "Uno o mas campos de la solicitud no cumplen el contrato esperado.",
            "instance": str(request.url.path),
            "errors": errors,
        }
        return JSONResponse(
            status_code=422,
            content=body,
            media_type="application/problem+json",
        )
