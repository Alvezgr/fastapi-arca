# FastAPI ARCA Service

Async FastAPI microservice for interacting with ARCA (formerly AFIP) Web Services.

## Features

- **Async Architecture**: Uses `fastapi`, `sqlalchemy[asyncio]`, `zeep[async]`, and `httpx` for non-blocking I/O.
- **ARCA Integration**: Full implementation of Authentication (LoginCMS) and Electronic Billing (WSFE).
- **PDF Generation**: Generates invoices using Jinja2 templates and WeasyPrint.
- **Database**: PostgreSQL with Alembic migrations.

## Prerequisites

- Python 3.10+
- Poetry
- PostgreSQL
- GTK/Pango/Cairo (for WeasyPrint)

## Installation

1. Install dependencies:
   ```bash
   poetry install
   ```

2. Configure environment:
   Copy `.env.example` to `.env` (or set env vars):
   ```
   DATABASE_URL=postgresql+asyncpg://user:password@localhost/fastapi_arca
   ARCA_PRODUCTION_URL=...
   IS_SANDBOX=True
   ```

3. Run Migrations:
   ```bash
   poetry run python -m alembic upgrade head
   ```

4. Load Metadata (Fixtures):
   ```bash
   poetry run python scripts/load_metadata_async.py
   ```

## Running the Server

```bash
poetry run uvicorn fastapi_arca.main:app --reload
```

## API Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Migration from Django-AFIP

This project is a port of `django-afip`. The database schema uses `arca_` prefixes instead of `afip_`.
Key differences:
- No Django Admin (use SQLAdmin or API).
- Async-first.
- File storage for keys/certs is path-based, not blob-based.
