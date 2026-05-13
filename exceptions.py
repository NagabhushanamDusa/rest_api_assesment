"""
exceptions.py — Custom exception classes for the application.

Why custom exceptions?
  - They carry meaning (BookNotFound is clearer than a generic Exception)
  - The error handler in main.py catches them and converts to proper HTTP responses
  - Business logic never needs to know about HTTP status codes
"""


class BookNotFoundError(Exception):
    """Raised when a book ID does not exist in our database."""
    def __init__(self, book_id: int):
        self.book_id = book_id
        super().__init__(f"Book with ID {book_id} not found in database.")


class BookAlreadyExistsError(Exception):
    """Raised when trying to store a book that already exists (duplicate ISBN)."""
    def __init__(self, isbn: str):
        self.isbn = isbn
        super().__init__(f"Book with ISBN '{isbn}' already exists.")


class ExternalAPINotFoundError(Exception):
    """Raised when Open Library returns 404 — the ISBN doesn't exist on their end."""
    def __init__(self, isbn: str):
        self.isbn = isbn
        super().__init__(f"ISBN '{isbn}' not found on Open Library.")


class ExternalAPIError(Exception):
    """Raised when Open Library returns any non-404 error (502 Bad Gateway)."""
    def __init__(self, message: str):
        super().__init__(message)


class ExternalAPITimeoutError(Exception):
    """Raised when the HTTP request to Open Library times out (503 Service Unavailable)."""
    def __init__(self):
        super().__init__("Open Library API is unreachable or timed out.")
