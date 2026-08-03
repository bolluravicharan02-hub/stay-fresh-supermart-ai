# Stay Fresh Super Mart AI Invoice Automation System — Backend Foundation

Stage 1 establishes a runnable FastAPI backend foundation. It deliberately contains no OCR, Google APIs, Playwright automation, database models, frontend, or authentication flow.

## Included

- Clean Architecture-ready package boundaries.
- Typed Pydantic Settings configuration for development, testing, and production.
- Production validation rules for PostgreSQL, secrets, debug mode, and host configuration.
- Loguru console logging, JSON file logs, rotating application/error logs, request and correlation IDs, and request timing.
- Centralized exception hierarchy and JSON error envelopes.
- SQLAlchemy 2.x engine, declarative `Base`, session factory, and session dependency only; no ORM models.
- FastAPI application factory, lifespan startup/shutdown, CORS, trusted-host validation, GZip, and request context middleware.
- Versioned `/api/v1/health` and `/api/v1/version` endpoints.
- Pytest health endpoint tests.
- Docker development setup and Alembic initialization scaffold.

## Local setup

1. Use Python 3.12 and change into this directory:

   ```bash
   cd backend
   ```

2. Create and activate a virtual environment:

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```

   On Windows PowerShell:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create local configuration:

   ```bash
   cp .env.example .env
   ```

5. Run the development server:

   ```bash
   uvicorn app.main:app --reload
   ```

The API is available at `http://127.0.0.1:8000`. Interactive documentation is available at `http://127.0.0.1:8000/docs` outside production mode.

## Verification

Run the automated Stage 1 tests:

```bash
pytest
```

Check liveness:

```bash
curl -i http://127.0.0.1:8000/api/v1/health
```

Check version information:

```bash
curl -i http://127.0.0.1:8000/api/v1/version
```

Responses include `X-Request-ID`, `X-Correlation-ID`, and `X-Process-Time-Ms` headers. JSON application and error logs are written to `logs/application.log` and `logs/error.log`.

## Docker development setup

1. Create `.env` from `.env.example`.
2. Start the API:

   ```bash
   docker compose up --build
   ```

3. Stop it with:

   ```bash
   docker compose down
   ```

## Configuration notes

- Development defaults to `sqlite:///./stay_fresh.db`.
- Production startup requires `APP_ENV=production`, `DEBUG=false`, a PostgreSQL `DATABASE_URL`, a non-default `SECRET_KEY`, and explicit non-wildcard `ALLOWED_HOSTS`.
- Never commit `.env`, runtime logs, uploads, databases, or credentials.
- Credentials are intentionally only represented by a protected directory in this stage.

## Stage boundary

Stage 1 does not implement database entities, migrations for business tables, OCR, Google integrations, document upload processing, product matching, VasyERP automation, frontend, or authentication endpoints.


## Stage 3: Google Cloud integration foundation

Stage 3 adds lazy, dependency-injected integration adapters for Google Document AI, Google Sheets, and secure local storage. It intentionally does **not** submit documents to Document AI, import product records, or implement matching.

Configure optional Google integrations using the variables documented in `.env.example`. Development supports a service-account JSON file using `GOOGLE_APPLICATION_CREDENTIALS`; use `chmod 600` on Unix-like systems. Production supports Application Default Credentials / workload identity when no file path is configured.

Operational endpoints:

- `GET /api/v1/system/health` — application, database, storage, Document AI, and Sheets status.
- `GET /api/v1/system/integrations` — storage and Google dependency status only.

An unconfigured Google dependency reports `not_configured`, rather than failing application startup. Once configured, its health check validates the configured Document AI processor or spreadsheet metadata.

Run all integration tests with `pytest tests/test_integrations.py -v`.


## Stage 4: Invoice upload and OCR pipeline

`POST /api/v1/invoices/upload` accepts one validated PDF, PNG, JPG/JPEG, or WEBP invoice (up to 25 MB). It stores the document safely and queues synchronous Document AI work through FastAPI `BackgroundTasks`. Use `GET /api/v1/invoices/{invoice_id}/status` for lifecycle progress and `GET /api/v1/invoices/{invoice_id}/ocr` for persisted raw OCR and structured parsed fields after processing completes.
