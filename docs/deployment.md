# Deployment

## Render

1. Connect the GitHub repository to Render.
2. Use `render.yaml` as the service blueprint.
3. Set environment variables:

- `ADMIN_API_KEY`
- `ANTHROPIC_API_KEY`

4. Add `credentials.json` only if Google Sheets import/export is required. For a production deployment, replace local files with a managed secret store or mounted secret.

## Runtime

The app starts with:

```bash
uvicorn api:app --host 0.0.0.0 --port $PORT
```

SQLite is suitable for the prototype stage. A production SaaS should move to a managed PostgreSQL database before real multi-customer usage.
