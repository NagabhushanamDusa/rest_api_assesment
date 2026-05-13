# Books REST API

A REST API built with FastAPI and MySQL that stores book metadata by ISBN, fetched from the [Open Library public API](https://openlibrary.org/dev/docs/api). Supports full CRUD operations with async database access.

**Why Open Library?** It is free, requires no API key, has stable structured JSON responses, and ISBN is a universal, well-defined identifier that maps naturally to a unique database constraint.

---

## Architecture Summary

The project uses a three-layer architecture:

- **API Layer** (`app/api/books.py`): Route handlers only. Validates requests (via Pydantic schemas), calls the service, returns HTTP responses. No business logic here.
- **Service Layer** (`app/services/`): Business logic and external API calls. Raises custom exceptions — never HTTP-specific code.
- **Data Layer** (`app/db/`): ORM models, database session, Pydantic schemas.

**Data flow for a POST /books request:**
1. FastAPI receives JSON `{"isbn": "9780547928227"}`
2. `BookCreateRequest` schema validates the ISBN format → returns 422 if invalid
3. Route calls `book_service.create_book(isbn, db)`
4. Service calls `open_library.fetch_book_metadata(isbn)` via `httpx.AsyncClient`
5. Service creates a `Book` ORM object and commits it to MySQL
6. If ISBN already exists, MySQL raises `IntegrityError` → service raises `BookAlreadyExistsError`
7. Global exception handler converts `BookAlreadyExistsError` → HTTP 409
8. Route returns the stored record as HTTP 201

---

## Prerequisites

| Tool | Minimum Version |
|------|----------------|
| Python | 3.10+ |
| MySQL | 8.0+ |
| pip | 23.0+ |
| Git | any recent version |

---

## Setup Instructions

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd rest_api_project

# 2. Create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create the MySQL database (run in MySQL shell)
#    mysql -u root -p
#    CREATE DATABASE books_api;
#    EXIT;

# 5. Configure environment variables
cp .env.example .env
# Edit .env with your MySQL password and settings

# 6. Create the database table
python init_db.py

# 7. Start the server
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`  
Interactive docs: `http://localhost:8000/docs`

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | ✅ Yes | — | Full MySQL connection string |
| `OPEN_LIBRARY_BASE_URL` | No | `https://openlibrary.org` | Base URL for Open Library API |
| `HTTP_TIMEOUT` | No | `10` | Timeout in seconds for external API calls |

---

## API Reference

### POST /books — Create a book record

**Request body:**
```json
{ "isbn": "9780547928227" }
```
Hyphens are stripped automatically: `"978-0-547-92822-7"` also works.

**Responses:**

| Code | Meaning | Example body |
|------|---------|-------------|
| 201 | Created | `{"id": 1, "isbn": "9780547928227", "title": "The Hobbit", ...}` |
| 409 | Duplicate ISBN | `{"detail": "Book with ISBN '...' already exists."}` |
| 422 | Invalid ISBN format | `{"detail": [{"loc": ["body","isbn"], "msg": "..."}]}` |
| 404 | ISBN not on Open Library | `{"detail": "ISBN '...' not found on Open Library."}` |
| 502 | Open Library error | `{"detail": "Open Library returned status 500 ..."}` |
| 503 | Open Library unreachable | `{"detail": "Open Library API is unreachable or timed out."}` |

---

### GET /books/{id} — Retrieve a stored book

No request body. Never calls external API.

| Code | Meaning |
|------|---------|
| 200 | Book found — returns full record |
| 404 | No book with this ID in the database |

---

### PUT /books/{id} — Refresh book metadata

No request body. Re-fetches from Open Library and updates the stored record.

| Code | Meaning |
|------|---------|
| 200 | Updated successfully — returns new record |
| 404 | No book with this ID, or ISBN no longer on Open Library |
| 502 | Open Library error |
| 503 | Open Library unreachable |

---

### DELETE /books/{id} — Delete a book

No request body. Returns empty body on success.

| Code | Meaning |
|------|---------|
| 204 | Deleted successfully (empty response body) |
| 404 | No book with this ID |

---

## Running the Tests

Install the test extras (included in requirements.txt):
```bash
pip install aiosqlite  # needed for in-memory SQLite in tests
```

Run all tests:
```bash
pytest -v
```

Run only unit tests:
```bash
pytest tests/test_unit.py -v
```

Run only integration tests:
```bash
pytest tests/test_integration.py -v
```

**Unit tests** (`test_unit.py`) cover:
- ISBN format validation (valid, too short, letters, empty, URL format, spaces)
- Open Library response mapping (full response, missing fields, year extraction)
- Service layer duplicate detection and not-found logic (all I/O mocked)

**Integration tests** (`test_integration.py`) cover all 9 required scenarios:
POST success (201), POST duplicate (409), POST invalid (422), GET found (200), GET not found (404), PUT success (200), PUT not found (404), DELETE success (204), DELETE not found (404), plus bonus: timeout (503) and upstream error (502).

---

## Design Decisions

- **Open Library over GitHub API**: No API key required, simpler auth setup, ISBN is a natural unique identifier with built-in format validation rules.
- **Custom exception hierarchy**: Exceptions carry semantic meaning (BookNotFoundError vs generic Exception). Global handlers in main.py convert them to HTTP responses, keeping routes thin.
- **MySQL UNIQUE constraint on isbn**: Enforced at the DB level, not just application code. This prevents duplicate records even under concurrent requests that both pass application-level checks simultaneously.
- **`httpx.AsyncClient`**: Chosen over `aiohttp` for its requests-compatible API and first-class FastAPI compatibility. Timeout is configurable via env var.
- **SQLite for tests**: Avoids requiring a real MySQL instance to run tests. The async SQLite driver (`aiosqlite`) mirrors the async MySQL driver's interface.

---

## Assumptions

- Open Library's `/isbn/{isbn}.json` endpoint is treated as authoritative — if it returns 404, we return 404 to the caller.
- Author names are stored as author key strings (e.g. `/authors/OL26320A`) rather than resolved names, to avoid N+1 HTTP requests per book creation.
- The `updated_at` column is updated on every PUT — we do not compare old vs new data.
- ISBN-10 and ISBN-13 are both accepted without checksum validation (format only).

---

## Troubleshooting

**`sqlalchemy.exc.OperationalError: Can't connect to MySQL server`**
→ Check that MySQL is running and that `DATABASE_URL` in your `.env` matches your MySQL host, port, username, and password.

**`ModuleNotFoundError: No module named 'aiomysql'`**
→ Run `pip install -r requirements.txt` inside your activated virtual environment.

**`422 Unprocessable Entity` on a valid-looking ISBN**
→ Check that your request body is JSON with the key `"isbn"`, not a query parameter or form field. Example: `curl -X POST http://localhost:8000/books/ -H "Content-Type: application/json" -d '{"isbn":"9780547928227"}'`

---

## Rate Limits

Open Library allows generous unauthenticated access (typically hundreds of requests per hour). No API key is required. This service does not implement internal rate limiting — add a caching layer or API key if higher throughput is needed.
