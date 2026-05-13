"""
db/schemas.py — Pydantic schemas for request validation and response serialization.

What are Pydantic schemas?
  - They define the SHAPE of data coming IN (requests) and going OUT (responses)
  - FastAPI uses them automatically to validate request bodies
  - Invalid data → 422 Unprocessable Entity returned automatically
  - They are separate from ORM models (models = DB shape, schemas = API shape)

Flow:
  HTTP Request JSON → BookCreateRequest (validate input)
  MySQL Row (Book ORM) → BookResponse (serialize output)
"""

import re
from datetime import datetime
from pydantic import BaseModel, field_validator, ConfigDict


# ─────────────────────────────────────────────
# REQUEST SCHEMAS (what the client sends us)
# ─────────────────────────────────────────────

class BookCreateRequest(BaseModel):
    """
    Schema for POST /books — the client must send an ISBN.

    Validation rules (enforced BEFORE any DB or API call):
      - Must be a string
      - Must be a valid ISBN-10 or ISBN-13 format
      - Hyphens are stripped and whitespace trimmed automatically
    """
    isbn: str

    @field_validator("isbn")
    @classmethod
    def validate_isbn(cls, value: str) -> str:
        # Strip whitespace and remove hyphens (common in printed ISBNs)
        cleaned = value.strip().replace("-", "").replace(" ", "")

        # ISBN-10: exactly 10 digits (last char can be X)
        # ISBN-13: exactly 13 digits
        isbn10_pattern = re.compile(r"^\d{9}[\dX]$")
        isbn13_pattern = re.compile(r"^\d{13}$")

        if not (isbn10_pattern.match(cleaned) or isbn13_pattern.match(cleaned)):
            raise ValueError(
                f"'{value}' is not a valid ISBN. "
                "Expected ISBN-10 (10 digits) or ISBN-13 (13 digits). "
                "Hyphens are allowed and will be stripped."
            )

        return cleaned  # Return the cleaned version


# ─────────────────────────────────────────────
# RESPONSE SCHEMAS (what we send back to client)
# ─────────────────────────────────────────────

class BookResponse(BaseModel):
    """
    Schema for API responses — represents a stored book record.

    model_config with from_attributes=True allows creating this
    from a SQLAlchemy ORM object directly:
        BookResponse.model_validate(book_orm_object)
    """
    id: int
    isbn: str
    title: str
    authors: str | None
    publish_year: int | None
    publisher: str | None
    cover_url: str | None
    subjects: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    """Standard error response shape for all error cases."""
    detail: str
