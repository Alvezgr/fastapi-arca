# FastAPI ARCA Service

Async FastAPI microservice for interacting with ARCA (formerly AFIP) Web Services.

**Credits**: This project is originally based on [django-afip](https://github.com/WhyNotHugo/django-afip) by Hugo Osvaldo Barrera. We acknowledge and thank him for his excellent work in reverse engineering and implementing the AFIP web services logic.

## Features

- **Async Architecture**: Uses `fastapi`, `sqlalchemy[asyncio]`, `zeep[async]`, and `httpx` for non-blocking I/O.
- **ARCA Integration**: Full implementation of Authentication (LoginCMS) and Electronic Billing (WSFE).
- **PDF Generation**: Generates invoices using Jinja2 templates and WeasyPrint.
- **Database**: PostgreSQL with Alembic migrations.
- **Cloud Storage**: Support for S3/R2 storage for keys and certificates.

## Prerequisites

- Python 3.10+
- uv (Package Manager)
- PostgreSQL
- GTK/Pango/Cairo (for WeasyPrint)

## Installation

1. Install uv:
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. Install dependencies:
   ```bash
   uv sync
   ```

3. Configure environment:
   Copy `.env.example` to `.env` (or set env vars):
   ```
   DATABASE_URL=postgresql+asyncpg://user:password@localhost/fastapi_arca
   ARCA_PRODUCTION_URL=...
   IS_SANDBOX=True
   STORAGE_BACKEND=local # or s3
   ```

4. Run Migrations:
   ```bash
   uv run python -m alembic upgrade head
   ```

5. Load Metadata (Fixtures):
   ```bash
   uv run python scripts/load_metadata_async.py
   ```

## Running the Server

```bash
uv run uvicorn fastapi_arca.main:app --reload
```

## Running Tests

```bash
uv run pytest
```

## API Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Migration from Django-AFIP

This project is a port of `django-afip`. The database schema uses `arca_` prefixes instead of `afip_`.
Key differences:
- No Django Admin (use SQLAdmin or API).
- Async-first.
- File storage for keys/certs is path-based (supports S3), not blob-based.
