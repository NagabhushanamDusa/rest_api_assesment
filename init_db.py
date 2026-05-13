"""
init_db.py — Database initialization script.

Run this ONCE to create the 'books' table in MySQL:
    python init_db.py

What it does:
  - Connects to MySQL using settings from your .env file
  - Creates the 'books' table if it doesn't already exist
  - Safe to run multiple times (uses CREATE TABLE IF NOT EXISTS logic via checkfirst=True)

Prerequisites:
  - MySQL is running
  - The database specified in DATABASE_URL already exists
  - Create the DB manually first:
      mysql -u root -p
      CREATE DATABASE books_api;
      EXIT;
"""

import asyncio
from app.db.database import engine, Base
from app.db.models import Book  # noqa: F401 — must import so Base knows about this model


async def init_db():
    print("Connecting to MySQL...")
    async with engine.begin() as conn:
        # Creates all tables defined in models.py
        # checkfirst=True means it won't error if tables already exist
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Database tables created successfully!")
    print("   Table created: books")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_db())
