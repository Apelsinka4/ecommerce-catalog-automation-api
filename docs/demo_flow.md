# Demo Flow

1. Start the API:

```bash
uvicorn api:app --reload
```

2. Open the admin panel:

```text
http://127.0.0.1:8000
```

3. Use `dev-admin-key` as the local API key, or set `ADMIN_API_KEY` in `.env`.

4. Open Projects and configure a client:

- `client_id`: `demo_shop`
- `import_source`: `csv`
- `import_path`: `imports/sample_products.csv`
- `github_repo`: `owner/repo`
- `feed_filename`: `feed.xml`

5. Run Pipeline from the top bar and open Jobs to see the queued background task.

6. Open Products to inspect generated or fallback catalog records.

7. Open Review Queue, approve a product, then check Dashboard for the publishable count.

8. Use the API endpoints in a portfolio walkthrough:

- `GET /clients`
- `POST /pipeline/run?client_id=demo_shop`
- `GET /jobs?client_id=demo_shop`
- `GET /products?client_id=demo_shop`
- `POST /products/{product_id}/approve`
