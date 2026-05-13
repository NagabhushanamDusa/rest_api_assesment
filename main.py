"""
main.py — FastAPI application entry point.

This file:
  1. Creates the FastAPI app instance
  2. Registers global exception handlers (converts custom exceptions → HTTP responses)
  3. Includes the router (all /books routes)

Global exception handlers are the key pattern here:
  - Service layer raises: BookNotFoundError
  - Handler catches it: returns HTTP 404 {"detail": "..."}
  - Routes stay clean — no try/except in route handlers
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.books import router as books_router
from app.exceptions import (
    BookAlreadyExistsError,
    BookNotFoundError,
    ExternalAPIError,
    ExternalAPINotFoundError,
    ExternalAPITimeoutError,
)

# ─────────────────────────────────────────────
# Create the FastAPI app
# ─────────────────────────────────────────────

app = FastAPI(
    title="Books REST API",
    description=(
        "A REST API that stores book metadata by ISBN, "
        "fetched from the Open Library public API. "
        "Supports CRUD operations with async MySQL storage."
    ),
    version="1.0.0",
)


# ─────────────────────────────────────────────
# Global Exception Handlers
#
# These catch custom exceptions raised anywhere in the app
# and return the correct HTTP response automatically.
# ─────────────────────────────────────────────

@app.exception_handler(BookNotFoundError)
async def book_not_found_handler(request: Request, exc: BookNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)},
    )


@app.exception_handler(BookAlreadyExistsError)
async def book_already_exists_handler(request: Request, exc: BookAlreadyExistsError):
    return JSONResponse(
        status_code=409,
        content={"detail": str(exc)},
    )


@app.exception_handler(ExternalAPINotFoundError)
async def external_not_found_handler(request: Request, exc: ExternalAPINotFoundError):
    return JSONResponse(
        status_code=404,
        content={"detail": str(exc)},
    )


@app.exception_handler(ExternalAPITimeoutError)
async def external_timeout_handler(request: Request, exc: ExternalAPITimeoutError):
    return JSONResponse(
        status_code=503,
        content={"detail": str(exc)},
    )


@app.exception_handler(ExternalAPIError)
async def external_api_error_handler(request: Request, exc: ExternalAPIError):
    return JSONResponse(
        status_code=502,
        content={"detail": str(exc)},
    )


# ─────────────────────────────────────────────
# Register Routes
# ─────────────────────────────────────────────

app.include_router(books_router)


@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {"status": "ok", "message": "Books API is running"}
