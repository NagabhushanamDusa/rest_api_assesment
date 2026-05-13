"""
api/books.py — FastAPI route handlers (the API layer).

This is the THINNEST layer. Each route handler:
  1. Receives and validates the request (Pydantic does this automatically)
  2. Calls the service layer
  3. Returns the response

Rules for this layer:
  ✅ Handle HTTP concerns (status codes, response format)
  ✅ Call service functions
  ❌ Never contain business logic
  ❌ Never query the database directly
  ❌ Never call external APIs directly
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.schemas import BookCreateRequest, BookResponse
from app.services import book_service

# APIRouter groups related routes under a common prefix
router = APIRouter(prefix="/books", tags=["Books"])


@router.post(
    "/",
    response_model=BookResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Store a new book by ISBN",
    responses={
        201: {"description": "Book created and stored successfully"},
        409: {"description": "Book with this ISBN already exists"},
        422: {"description": "Invalid ISBN format"},
        404: {"description": "ISBN not found on Open Library"},
        502: {"description": "Open Library API returned an error"},
        503: {"description": "Open Library API is unreachable"},
    },
)
async def create_book(
    request: BookCreateRequest,  # FastAPI validates this automatically → 422 on failure
    db: AsyncSession = Depends(get_db),  # Injects a DB session
):
    """
    Fetch book metadata from Open Library by ISBN and store it.

    - Send `{"isbn": "9780547928227"}` in the request body
    - Hyphens are stripped automatically: `"978-0-547-92822-7"` also works
    """
    book = await book_service.create_book(request.isbn, db)
    return book


@router.get(
    "/{book_id}",
    response_model=BookResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve a stored book by ID",
    responses={
        200: {"description": "Book found and returned"},
        404: {"description": "No book with this ID in the database"},
    },
)
async def get_book(
    book_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve a stored book by its database integer ID.
    This endpoint never calls the external API.
    """
    book = await book_service.get_book(book_id, db)
    return book


@router.put(
    "/{book_id}",
    response_model=BookResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh book metadata from Open Library",
    responses={
        200: {"description": "Book refreshed with latest data"},
        404: {"description": "No book with this ID, or ISBN no longer on Open Library"},
        502: {"description": "Open Library API returned an error"},
        503: {"description": "Open Library API is unreachable"},
    },
)
async def refresh_book(
    book_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Re-fetch fresh metadata from Open Library for an existing book record.
    Updates all fields and the updated_at timestamp.
    """
    book = await book_service.refresh_book(book_id, db)
    return book


@router.delete(
    "/{book_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a stored book",
    responses={
        204: {"description": "Book deleted successfully (empty response body)"},
        404: {"description": "No book with this ID in the database"},
    },
)
async def delete_book(
    book_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a stored book by its database integer ID.
    Returns HTTP 204 No Content on success (no response body).
    """
    await book_service.delete_book(book_id, db)
    # No return value → FastAPI sends 204 No Content automatically
