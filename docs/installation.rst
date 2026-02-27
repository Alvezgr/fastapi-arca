Installation
============

We use `uv` for package management.

Prerequisites
-------------

*   Python 3.10 or higher
*   PostgreSQL database
*   System dependencies for PDF generation (GTK/Pango):
    *   **Ubuntu/Debian**: ``sudo apt-get install python3-pip python3-cffi python3-brotli libpango-1.0-0 libpangoft2-1.0-0``
    *   **MacOS**: ``brew install pango``

Install uv
----------

.. code-block:: sh

    curl -LsSf https://astral.sh/uv/install.sh | sh

Install Dependencies
--------------------

Clone the repository and sync dependencies:

.. code-block:: sh

    uv sync

Configuration
-------------

Create a ``.env`` file based on ``.env.example``:

.. code-block:: sh

    DATABASE_URL=postgresql+asyncpg://user:password@localhost/fastapi_arca
    ARCA_PRODUCTION_URL=https://wsaa.afip.gov.ar/ws/services/LoginCms?wsdl
    IS_SANDBOX=True
    STORAGE_BACKEND=local

Database Setup
--------------

Apply database migrations:

.. code-block:: sh

    uv run python -m alembic upgrade head

Load Metadata
-------------

Populate the database with ARCA metadata types (Receipt Types, VAT Types, etc.):

.. code-block:: sh

    uv run python scripts/load_metadata_async.py

Run Server
----------

Start the development server:

.. code-block:: sh

    uv run uvicorn fastapi_arca.main:app --reload

The API will be available at http://localhost:8000.
Docs at http://localhost:8000/docs.
