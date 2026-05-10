# E-commerce Catalog Automation API

## Business Value

Automates product catalog operations for e-commerce teams: imports raw product data, generates SEO-ready content, supports human review, and publishes only approved catalog records. The prototype reduces manual copywriting, spreadsheet cleanup, moderation tracking, and feed update work.

## How It Works (Features)

- Imports product drafts from Google Sheets, CSV, or XML and normalizes them into a shared catalog model.
- Enriches products from donor URLs with `requests` and `BeautifulSoup` when title, description, price, or images are missing.
- Generates structured JSON content with Anthropic Claude: titles, HTML descriptions, short descriptions, flat attributes, and SEO metadata.
- Runs a FastAPI admin API with API-key protection, SQLite-backed client projects, background pipeline jobs, review statuses, Google Sheets export, and GitHub YML/XML feed synchronization.

## Tech Stack

- Python
- FastAPI
- Uvicorn
- SQLite
- Anthropic Python SDK
- Google API Python Client
- Google Auth
- BeautifulSoup4
- Requests
- PyGithub
- python-dotenv
- Pytest

## Quick Start

1. Clone repo.

```bash
git clone https://github.com/Apelsinka4/ecommerce-catalog-automation-api.git
cd ecommerce-catalog-automation-api
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Create a `.env` file.

```bash
cp .env.example .env
```

Set `ADMIN_API_KEY` and `ANTHROPIC_API_KEY`. For Google Sheets import/export, add `credentials.json` to the project root and configure `GOOGLE_APPLICATION_CREDENTIALS=credentials.json`.

4. Run the API and admin panel.

```bash
uvicorn api:app --reload
```

Open `http://127.0.0.1:8000` and enter the API key from `.env`.

5. Run tests.

```bash
pytest -q
```

## SaaS Prototype Scope

- API-key protected admin surface.
- Client/project configuration stored in SQLite instead of only JSON files.
- Background pipeline jobs with queue/run status tracking.
- Admin UI for projects, jobs, products, review, and manual product creation.
- GitHub Actions CI for compile and test checks.
- Render deployment blueprint via `render.yaml`.
- Demo walkthrough in `docs/demo_flow.md`.
