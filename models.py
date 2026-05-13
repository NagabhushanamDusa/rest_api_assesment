"""
db/models.py — ORM (Object Relational Mapper) model for the books table.

What is an ORM?
  Instead of writing raw SQL like:
      CREATE TABLE books (id INT PRIMARY KEY, ...)
      SELECT * FROM books WHERE id = 1

  We define Python classes, and SQLAlchemy generates the SQL automatically.
  This means: Python objects ↔ Database rows

The Book class below maps to the 'books' table in MySQL.
Each class attribute = one database column.
"""

from datetime import datetime
from sqlalchemy import String, Text, DateTime, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Book(Base):
    """
    Represents a book record stored in MySQL.

    Table: books
    Columns:
      id          → auto-incrementing integer primary key
      isbn        → the ISBN-13 identifier (UNIQUE — no duplicates allowed)
      title       → book title from Open Library
      authors     → comma-separated author names
      publish_year→ year of first publication
      publisher   → publisher name
      cover_url   → URL to book cover image
      subjects    → comma-separated subjects/genres
      created_at  → when we first stored this record
      updated_at  → when we last refreshed this record from Open Library
    """

    __tablename__ = "books"

    # Primary key — auto-incremented by MySQL
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # ISBN must be unique — enforced at the DB level (not just application code)
    # This means MySQL will reject duplicates even if our code misses it
    isbn: Mapped[str] = mapped_column(String(20), nullable=False, index=True)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    authors: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    publish_year: Mapped[int | None] = mapped_column(nullable=True)
    publisher: Mapped[str | None] = mapped_column(String(500), nullable=True)
    cover_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    subjects: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps — server_default means MySQL sets these automatically
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Unique constraint at the database level
    # This is what prevents duplicate ISBNs even under concurrent requests
    __table_args__ = (
        UniqueConstraint("isbn", name="uq_books_isbn"),
    )

    def __repr__(self) -> str:
        return f"<Book id={self.id} isbn={self.isbn!r} title={self.title!r}>"
