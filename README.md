# Project Title

E-commerce Catalog Automation API

## Business Value

Automates product catalog preparation for e-commerce teams by importing raw product data, generating SEO-ready product content, and publishing only approved items. Reduces manual copywriting, review tracking, and Prom.ua feed update work.

## How It Works (Features)

- Imports product drafts from Google Sheets, CSV, or XML and normalizes rows into a shared product model.
- Parses donor product pages with `requests` and `BeautifulSoup` when source URLs need title, description, price, or image enrichment.
- Generates structured JSON content with Anthropic Claude, including product titles, HTML descriptions, short descriptions, flat attributes, and SEO metadata.
- Stores products and pipeline runs in SQLite, exposes CRUD/review endpoints with FastAPI, exports approved products to Google Sheets, and syncs a YML/XML feed to GitHub via PyGithub.

## Tech Stack

- Python
- FastAPI
- Uvicorn
- Anthropic Python SDK
- Google API Python Client
- Google Auth
- BeautifulSoup4
- Requests
- PyGithub
- python-dotenv
- SQLite

## Quick Start

1. Clone repo.

```bash
git clone <repository-url>
cd automation-saas
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Create a `.env` file.

```bash
cp .env.example .env
```

Set `ANTHROPIC_API_KEY`. For Google Sheets import/export, add `credentials.json` to the project root and configure `GOOGLE_APPLICATION_CREDENTIALS=credentials.json`.

4. Configure `clients/client_foxxi.json`.

Set `google_sheet_id`, `github_token`, `github_repo`, `import_source`, and `import_path` when using CSV or XML imports.

5. Run the pipeline script.

```bash
python main.py
```

6. Run the API and admin panel.

```bash
uvicorn api:app --reload
```

Open `http://127.0.0.1:8000`.
