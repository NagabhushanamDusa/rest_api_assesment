"""
services/book_service.py — Business logic for book operations.

This is the SERVICE LAYER — the heart of the application.
It sits between the API layer (routes) and the data layer (DB).

Rules for the service layer:
  ✅ Contains all business logic
  ✅ Calls the external API (open_library.py)
  ✅ Reads/writes to the database
  ✅ Raises custom exceptions (never HTTP responses)
  ❌ Never imports FastAPI (no Request, Response, HTTPException here)
  ❌ Never knows about HTTP status codes

Why this separation?
  - Routes become thin (just call service → return response)
  - Business logic is testable without starting a web server
  - Easy to swap the DB or API without touching routes
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.db.models import Book
from app.exceptions import BookAlreadyExistsError, BookNotFoundError
from app.services.open_library import fetch_book_metadata


async def create_book(isbn: str, db: AsyncSession) -> Book:
    """
    Fetches book data from Open Library and stores it in the database.

    Steps:
      1. Fetch metadata from Open Library (raises ExternalAPI* exceptions on failure)
      2. Create a Book ORM object
      3. Add to DB — if ISBN already exists, MySQL raises IntegrityError
      4. Commit and return the saved record

    Args:
        isbn: Cleaned, validated ISBN string
        db: Database session (provided by FastAPI dependency injection)

    Returns:
        The newly created Book record with its database-assigned ID

    Raises:
        BookAlreadyExistsError: if this ISBN is already in the database
        ExternalAPINotFoundError: if Open Library doesn't have this ISBN
        ExternalAPITimeoutError: if Open Library is unreachable
        ExternalAPIError: if Open Library returns any other error
    """
    # Step 1: Fetch from external API
    # If this raises, we never touch the database
    book_data = await fetch_book_metadata(isbn)

    # Step 2: Build the ORM object
    book = Book(**book_data)

    # Step 3: Add to session and commit
    db.add(book)
    try:
        await db.commit()
        await db.refresh(book)  # Reload from DB to get auto-set fields (id, created_at, etc.)
        return book

    except IntegrityError:
        # MySQL rejected the insert because the ISBN already exists (UNIQUE constraint)
        await db.rollback()
        raise BookAlreadyExistsError(isbn)


async def get_book(book_id: int, db: AsyncSession) -> Book:
    """
    Retrieves a book from the local database by its integer ID.

    This endpoint NEVER calls the external API — only reads from DB.

    Args:
        book_id: The database-assigned integer ID
        db: Database session

    Returns:
        The found Book record

    Raises:
        BookNotFoundError: if no book with this ID exists
    """
    # SELECT * FROM books WHERE id = book_id LIMIT 1
    result = await db.execute(select(Book).where(Book.id == book_id))
    book = result.scalar_one_or_none()

    if book is None:
        raise BookNotFoundError(book_id)

    return book


async def refresh_book(book_id: int, db: AsyncSession) -> Book:
    """
    Re-fetches fresh metadata from Open Library and updates the stored record.

    Use case: The book's data on Open Library may have been updated
    (new cover, more subjects, corrected publisher, etc.)

    Steps:
      1. Find the existing record in DB (404 if not found)
      2. Re-fetch fresh data from Open Library using the stored ISBN
      3. Update all fields on the ORM object
      4. Commit — SQLAlchemy sees the changed fields and issues UPDATE

    Args:
        book_id: The database-assigned integer ID
        db: Database session

    Returns:
        The updated Book record

    Raises:
        BookNotFoundError: if no book with this ID exists
        ExternalAPINotFoundError: if the ISBN no longer exists on Open Library
        ExternalAPITimeoutError / ExternalAPIError: on API failures
    """
    # Step 1: Get existing record
    book = await get_book(book_id, db)

    # Step 2: Re-fetch from Open Library using the stored ISBN
    fresh_data = await fetch_book_metadata(book.isbn)

    # Step 3: Update fields (SQLAlchemy tracks changes automatically)
    book.title = fresh_data["title"]
    book.authors = fresh_data["authors"]
    book.publish_year = fresh_data["publish_year"]
    book.publisher = fresh_data["publisher"]
    book.cover_url = fresh_data["cover_url"]
    book.subjects = fresh_data["subjects"]
    # updated_at is handled by the ORM (onupdate=func.now())

    # Step 4: Commit the update
    await db.commit()
    await db.refresh(book)
    return book


async def delete_book(book_id: int, db: AsyncSession) -> None:
    """
    Removes a book record from the database.

    Args:
        book_id: The database-assigned integer ID
        db: Database session

    Returns:
        None (caller returns HTTP 204 No Content)

    Raises:
        BookNotFoundError: if no book with this ID exists
    """
    book = await get_book(book_id, db)
    await db.delete(book)
    await db.commit()
