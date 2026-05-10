from __future__ import annotations

import logging
from typing import Any

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from modules.auth import require_api_key
from modules.catalog_service import CatalogPipelineService
from modules.config import load_client_config, load_environment
from modules.domain import ReviewStatus
from modules.repository import AutomationRepository

logger = logging.getLogger(__name__)

app = FastAPI(title="E-commerce Catalog Automation API", version="0.2.0")
app.mount("/static", StaticFiles(directory="web"), name="static")

load_environment()
DEFAULT_CONFIG_PATH = "clients/client_foxxi.json"
default_config = load_client_config(DEFAULT_CONFIG_PATH)
repository = AutomationRepository(default_config.database_path)
repository.save_client(default_config)


@app.get("/")
def admin_panel() -> FileResponse:
    return FileResponse("web/index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "E-commerce Catalog Automation API"}


@app.get("/clients", dependencies=[Depends(require_api_key)])
def list_clients() -> list[dict]:
    return repository.list_clients()


@app.post("/clients", dependencies=[Depends(require_api_key)])
def upsert_client(payload: dict[str, Any]) -> dict:
    if not payload.get("client_id"):
        raise HTTPException(status_code=400, detail="client_id is required")
    return repository.upsert_client_from_payload(payload)


@app.get("/clients/{client_id}", dependencies=[Depends(require_api_key)])
def get_client(client_id: str) -> dict:
    client = repository.get_client(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@app.patch("/clients/{client_id}", dependencies=[Depends(require_api_key)])
def update_client(client_id: str, payload: dict[str, Any]) -> dict:
    current = repository.get_client(client_id)
    if current is None:
        raise HTTPException(status_code=404, detail="Client not found")
    merged = {**current, **payload, "client_id": client_id}
    return repository.upsert_client_from_payload(merged)


@app.get("/products", dependencies=[Depends(require_api_key)])
def list_products(
    client_id: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    return repository.list_products(client_id=client_id, status=status, limit=limit)


@app.get("/review-queue", dependencies=[Depends(require_api_key)])
def review_queue(
    client_id: str | None = None,
    review_status: str = Query(default="pending"),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    return repository.list_review_queue(client_id=client_id, review_status=review_status, limit=limit)


@app.get("/catalog/publishable", dependencies=[Depends(require_api_key)])
def publishable_catalog(client_id: str | None = None) -> dict:
    selected_client_id = client_id or default_config.client_id
    products = repository.list_publishable_products(selected_client_id)
    return {
        "client_id": selected_client_id,
        "publishable_count": len(products),
        "products": [
            {
                "product_id": product.product_id,
                "title": product.content.title if product.content else product.source.title,
                "sku": product.source.sku,
                "brand": product.source.brand,
                "category": product.source.category,
                "review_status": product.review_status.value,
            }
            for product in products
        ],
    }


@app.get("/products/{product_id}", dependencies=[Depends(require_api_key)])
def get_product(product_id: str) -> dict:
    product = repository.get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/products", dependencies=[Depends(require_api_key)])
def create_product(payload: dict[str, Any]) -> dict:
    client_id = payload.get("client_id") or default_config.client_id
    if repository.get_client(client_id) is None:
        raise HTTPException(status_code=404, detail="Client not found")
    return repository.create_manual_product(client_id=client_id, payload=payload)


@app.patch("/products/{product_id}", dependencies=[Depends(require_api_key)])
def update_product(product_id: str, payload: dict[str, Any]) -> dict:
    product = repository.update_product(product_id, payload)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.delete("/products/{product_id}", dependencies=[Depends(require_api_key)])
def delete_product(product_id: str) -> dict:
    deleted = repository.delete_product(product_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"status": "deleted", "product_id": product_id}


@app.get("/runs", dependencies=[Depends(require_api_key)])
def list_runs(client_id: str | None = None, limit: int = Query(default=50, ge=1, le=200)) -> list[dict]:
    return repository.list_pipeline_runs(client_id=client_id, limit=limit)


@app.get("/jobs", dependencies=[Depends(require_api_key)])
def list_jobs(client_id: str | None = None, limit: int = Query(default=50, ge=1, le=200)) -> list[dict]:
    return repository.list_pipeline_jobs(client_id=client_id, limit=limit)


@app.get("/jobs/{job_id}", dependencies=[Depends(require_api_key)])
def get_job(job_id: int) -> dict:
    job = repository.get_pipeline_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.post("/pipeline/run", dependencies=[Depends(require_api_key)])
def enqueue_pipeline(
    background_tasks: BackgroundTasks,
    client_id: str | None = None,
) -> dict:
    selected_client_id = client_id or default_config.client_id
    config = repository.get_client_config(selected_client_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Client not found")
    job = repository.create_pipeline_job(selected_client_id)
    background_tasks.add_task(_run_pipeline_job, job["id"], selected_client_id)
    return job


@app.post("/products/{product_id}/approve", dependencies=[Depends(require_api_key)])
def approve_product(product_id: str, payload: dict[str, Any] | None = None) -> dict:
    payload = payload or {}
    product = repository.review_product(
        product_id,
        ReviewStatus.APPROVED,
        reviewer=payload.get("reviewer", "operator"),
        note=payload.get("note", ""),
    )
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/products/{product_id}/reject", dependencies=[Depends(require_api_key)])
def reject_product(product_id: str, payload: dict[str, Any] | None = None) -> dict:
    payload = payload or {}
    product = repository.review_product(
        product_id,
        ReviewStatus.REJECTED,
        reviewer=payload.get("reviewer", "operator"),
        note=payload.get("note", ""),
    )
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/products/{product_id}/request-revision", dependencies=[Depends(require_api_key)])
def request_revision(product_id: str, payload: dict[str, Any] | None = None) -> dict:
    payload = payload or {}
    product = repository.review_product(
        product_id,
        ReviewStatus.NEEDS_REVISION,
        reviewer=payload.get("reviewer", "operator"),
        note=payload.get("note", ""),
    )
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


def _run_pipeline_job(job_id: int, client_id: str) -> None:
    repository.start_pipeline_job(job_id)
    try:
        config = repository.get_client_config(client_id)
        if config is None:
            raise ValueError(f"Client not found: {client_id}")
        service = CatalogPipelineService(config, repository=repository)
        summary = service.run()
        repository.finish_pipeline_job(job_id, "completed", summary=summary)
    except Exception as exc:
        logger.exception("Pipeline job failed")
        repository.finish_pipeline_job(job_id, "failed", error_message=str(exc))
