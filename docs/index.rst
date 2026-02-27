fastapi-arca
============

**fastapi-arca** is an async FastAPI microservice for interacting with ARCA (formerly AFIP) web services. It currently implements WSFE (Electronic Billing) and WSAA (Authentication).

The code is available on GitHub_. Issues and contributions are welcome.

.. _GitHub: https://github.com/WhyNotHugo/django-afip  # URL might need update if fork

Features
--------

*   **Async Architecture**: Built on FastAPI, SQLAlchemy (Async), Zeep (Async), and HTTPX for high-performance non-blocking I/O.
*   **Receipt Validation**: Validate invoices and other receipt types with ARCA's WSFE service.
*   **PDF Generation**: Generate valid PDF files for receipts using Jinja2 templates and WeasyPrint (async compatible).
*   **Cloud Ready**: Native support for S3/R2 storage for keys and certificates.
*   **Modern Stack**: Uses ``uv`` for package management and ``alembic`` for migrations.

Design
------

``fastapi-arca`` is designed as a standalone microservice to handle the complexities of ARCA integration. It exposes a REST API to:

1.  Manage Taxpayers (credentials).
2.  Create and Validate Receipts (Invoices).
3.  Retrieve generated PDFs.

It is intended to be used by other applications (e.g., e-commerce, ERPs) via its API, decoupling the billing logic from your main application.

Unlike the previous ``django-afip``, this project focuses on performance and API-first interaction, suitable for serverless or containerized deployments.

Migration from django-afip
--------------------------

This project is a direct evolution of ``django-afip``. The database schema has been ported with minimal changes (table prefixes changed from ``afip_`` to ``arca_``).

Key differences:
*   **No Django Admin**: Management is done via API or SQLAdmin (optional).
*   **Async-First**: All network and DB operations are async.
*   **Storage**: Keys and certificates are stored via file paths (local or S3), not binary blobs in the database.

Requirements
------------

*   Python 3.10+
*   PostgreSQL
*   GTK/Pango/Cairo (required for WeasyPrint PDF generation)

Table of Contents
=================

.. toctree::
   :maxdepth: 2

   installation
   usage
   printables
   api
   security
   contributing
   changelog

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
