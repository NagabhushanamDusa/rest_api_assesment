"""
services/open_library.py — Fetches book metadata from the Open Library API.

Open Library is free, no API key required.
API docs: https://openlibrary.org/dev/docs/api

This module handles:
  - Making async HTTP requests to Open Library
  - Parsing the JSON response into a clean Python dict
  - Converting all external API errors into our custom exceptions
    (so the service layer never deals with raw httpx errors)

Why async HTTP?
  - Our FastAPI app is async (non-blocking)
  - If we used sync requests.get(), it would BLOCK the entire server
    during the HTTP call — no other requests could be served
  - httpx.AsyncClient() is non-blocking: while waiting for Open Library,
    the server can handle other incoming requests
"""

import httpx

from app.config import settings
from app.exceptions import (
    ExternalAPIError,
    ExternalAPINotFoundError,
    ExternalAPITimeoutError,
)


async def fetch_book_metadata(isbn: str) -> dict:
    """
    Fetches book metadata from Open Library by ISBN.

    Args:
        isbn: A cleaned ISBN-10 or ISBN-13 string (no hyphens)

    Returns:
        A dictionary with book fields ready to store in the database.

    Raises:
        ExternalAPINotFoundError: if Open Library has no record for this ISBN
        ExternalAPITimeoutError: if the request times out
        ExternalAPIError: if Open Library returns any other error
    """
    url = f"{settings.OPEN_LIBRARY_BASE_URL}/isbn/{isbn}.json"

    try:
        # async with creates the HTTP client and closes it automatically
        async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT) as client:
            response = await client.get(url)

    except httpx.TimeoutException:
        # Network timeout — return 503 Service Unavailable
        raise ExternalAPITimeoutError()
    except httpx.RequestError as exc:
        # DNS failure, connection refused, etc. — also 503
        raise ExternalAPITimeoutError()

    # Handle HTTP error status codes
    if response.status_code == 404:
        raise ExternalAPINotFoundError(isbn)

    if response.status_code != 200:
        raise ExternalAPIError(
            f"Open Library returned status {response.status_code} for ISBN {isbn}"
        )

    # Parse the JSON response
    data = response.json()

    # Extract and clean the data we care about
    return _parse_book_data(isbn, data)


def _parse_book_data(isbn: str, data: dict) -> dict:
    """
    Maps the raw Open Library JSON to our internal data structure.

    Open Library's response looks like:
    {
        "title": "The Hobbit",
        "authors": [{"key": "/authors/OL26320A"}],
        "publish_date": "1937",
        "publishers": ["George Allen & Unwin"],
        "covers": [8739161],
        "subjects": ["Fantasy fiction", "Dragons"]
    }

    We extract only what we need and provide sensible defaults for missing fields.
    """
    # Authors — Open Library gives author keys, not names directly in this endpoint
    # We join them as keys; for a production app you'd fetch each author's name
    authors_raw = data.get("authors", [])
    if authors_raw:
        # Each item is {"key": "/authors/OL123A"} — extract just the key
        author_keys = [a.get("key", "") for a in authors_raw if isinstance(a, dict)]
        authors_str = ", ".join(author_keys) if author_keys else None
    else:
        authors_str = None

    # Publish year — may be "1937" or "January 1937" etc.
    publish_date = data.get("publish_date", "")
    publish_year = _extract_year(publish_date)

    # Publishers — list of strings
    publishers = data.get("publishers", [])
    publisher_str = publishers[0] if publishers else None

    # Cover URL — Open Library cover IDs → URL
    covers = data.get("covers", [])
    cover_url = None
    if covers and covers[0] > 0:
        cover_url = f"https://covers.openlibrary.org/b/id/{covers[0]}-L.jpg"

    # Subjects — list of strings
    subjects = data.get("subjects", [])
    subjects_str = ", ".join(subjects[:10]) if subjects else None  # max 10 subjects

    return {
        "isbn": isbn,
        "title": data.get("title", "Unknown Title"),
        "authors": authors_str,
        "publish_year": publish_year,
        "publisher": publisher_str,
        "cover_url": cover_url,
        "subjects": subjects_str,
    }


def _extract_year(date_str: str) -> int | None:
    """Extracts a 4-digit year from strings like '1937', 'January 1937', '1st Jan 1937'."""
    import re
    match = re.search(r"\b(\d{4})\b", date_str)
    return int(match.group(1)) if match else None
