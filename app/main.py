"""FastAPI application factory for IT Helpdesk."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.database import init_db
from app.routes import router
from app.services import AppError

DEFAULT_DB_PATH = Path("data/app.db")


def create_app(db_path: str | Path = DEFAULT_DB_PATH) -> FastAPI:
    """Create and configure the IT Helpdesk FastAPI application."""
    resolved_path = Path(db_path)
    init_db(resolved_path)

    application = FastAPI(title="IT Helpdesk API", version="1.0.0")
    application.state.db_path = resolved_path

    @application.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        message = errors[0].get("msg", "Validation error.") if errors else "Validation error."
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "VALIDATION_ERROR", "message": message}},
        )

    @application.get("/health")
    def health(request: Request) -> JSONResponse:
        if request.query_params:
            return JSONResponse(
                status_code=422,
                content={
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Unknown query parameters are not allowed.",
                    }
                },
            )
        return JSONResponse(status_code=200, content={"status": "ok"})

    application.include_router(router)
    return application


app = create_app()
