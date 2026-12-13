# Business Intelligence Copilot

A full-stack business intelligence application for uploading datasets, exploring data quality, calculating statistical summaries, creating charts, and asking AI-assisted questions about business data.

## Current Features

- JWT-based registration, login, and protected API routes.
- CSV and XLSX upload with configurable size limit.
- Per-user dataset listing, preview, search, pagination, statistics, and deletion.
- Missing-value handling (mean, median, mode, or row removal) and duplicate removal. Cleaning creates a separate output file and preserves the uploaded source.
- Numeric statistical summaries, missing-value counts, categorical profiles, duplicate counts, and correlation matrices.
- Automated dataset insights: data-quality findings, column profiles, and potential numeric outliers using an explainable 1.5×IQR method.
- Bar, line, pie, and histogram chart data with a React/Recharts interface.
- Optional Google Gemini assistant that can use a small sample and schema from a selected dataset.
- Dashboard totals and recent dataset activity.
- CSV export.

## Technology Stack

**Backend:** Python, FastAPI, SQLAlchemy, PostgreSQL, Pandas, NumPy, JWT  
**Frontend:** React 18, Vite, Axios, Recharts, Lucide React  
**AI:** Google Gemini API (optional; requires an API key)

## Repository Layout

```text
backend/
  app/
    api/          # FastAPI route modules
    core/         # Configuration, database, security
    models/       # SQLAlchemy models
    services/     # Business logic
  tests/          # Backend unit tests
  main.py
  requirements.txt
frontend/
  src/
    components/
    App.jsx
    api.js
    styles.css
  package.json
README.md
```

## Prerequisites

- Python 3.10+
- PostgreSQL
- Node.js 18+ and npm

## Backend Setup (Windows PowerShell)

1. Create and activate a virtual environment:

   ```powershell
   cd backend
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install Python dependencies:

   ```powershell
   py -m pip install --upgrade pip
   py -m pip install -r requirements.txt
   ```

3. Create a PostgreSQL database, for example `bic_db`, then create `backend/.env`:

   ```env
   APP_NAME=Business Intelligence Copilot
   DATABASE_URL=postgresql://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/bic_db
   SECRET_KEY=REPLACE_WITH_A_LONG_RANDOM_SECRET
   GEMINI_API_KEY=
   UPLOAD_DIR=uploads
   MAX_UPLOAD_SIZE=10485760
   ```

   Keep `.env` private. Do not commit database passwords, JWT secrets, or provider API keys. Set a strong unique `SECRET_KEY` before running the application.

4. Start the API from the `backend` directory:

   ```powershell
   py -m uvicorn main:app --reload
   ```

5. Open the interactive API documentation at `http://127.0.0.1:8000/docs`.

The API is versioned under `/api/v1`. The root and `/health` endpoints are available for basic service checks.

## Frontend Setup

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Vite normally serves the frontend at `http://localhost:5173`. The API client currently targets `http://127.0.0.1:8000/api/v1`.

Create an account in the application, sign in, and upload a CSV or XLSX dataset to use the dataset features.

## Optional Gemini Setup

To enable the AI assistant, set a valid `GEMINI_API_KEY` in `backend/.env`, restart the backend, open a dataset, and ask a question in the **AI Business Insights** panel. The assistant sends the dataset schema and up to five sample rows with the question; avoid uploading sensitive or confidential data to external AI services.

## Main API Routes

All routes below are prefixed with `/api/v1` unless noted.

| Area | Routes |
|---|---|
| Authentication | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Datasets | `POST /datasets/upload`, `GET /datasets/`, `GET /datasets/{id}/preview`, `GET /datasets/{id}/statistics`, `DELETE /datasets/{id}` |
| Cleaning | `POST /cleaning/{id}` |
| Analytics | `GET /analytics/{id}/summary`, `GET /analytics/{id}/correlation`, `GET /analytics/{id}/insights` |
| Visualization | `GET /visualizations/{id}/columns`, `GET /visualizations/{id}/chart` |
| AI | `POST /ai/ask` |
| Dashboard | `GET /dashboard/overview` |
| Export | `GET /exports/{id}/csv` |

Protected routes require an `Authorization: Bearer <access_token>` header.

## Tests

From the `backend` directory:

```powershell
py -m pip install pytest
py -m pytest -q
```

The current automated tests cover analytics JSON serialization. API integration and full browser workflows should also be tested against a configured local PostgreSQL database.

## Development Status

This repository is under active development. The web application includes the backend routes and frontend panels listed above. Runtime compatibility, database migrations, deployment hardening, and broader automated integration coverage remain ongoing work. The current backend creates tables from SQLAlchemy models at application startup; a migration workflow has not yet been added.

## Author

**Harsh Juzhare** — B.Tech Information Technology Student  
GitHub: https://github.com/harshjuzhare


## PDF Business Reports

Dataset owners can download a PDF analysis report from the Dataset Details view.
The report includes dataset-level KPIs, missing-value quality checks, numeric
column profiles, explainable automated findings, recommendations, and a
methodology/limitations section.

- API: `GET /api/v1/exports/{dataset_id}/pdf`
- Authentication: required (Bearer token)
- Access control: users can export only datasets they own
- Output: downloadable PDF generated with ReportLab Platypus
- CSV export remains available at `GET /api/v1/exports/{dataset_id}/csv`

The report uses descriptive statistics and a deterministic 1.5 × IQR outlier
rule. Outlier flags are potential review items, not confirmed data errors.
