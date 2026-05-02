from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from modules.catalog_service import CatalogPipelineService
from modules.config import load_client_config, load_environment
from modules.domain import ReviewStatus
from modules.repository import AutomationRepository

app = FastAPI(title="AUTOMATION API", version="0.1.0")
app.mount("/static", StaticFiles(directory="web"), name="static")

load_environment()
DEFAULT_CONFIG_PATH = "clients/client_foxxi.json"
default_config = load_client_config(DEFAULT_CONFIG_PATH)
repository = AutomationRepository(default_config.database_path)


@app.get("/")
def admin_panel() -> FileResponse:
    return FileResponse("web/index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "AUTOMATION API"}


@app.get("/clients")
def list_clients() -> list[dict]:
    return repository.list_clients()


@app.get("/products")
def list_products(
    client_id: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    return repository.list_products(client_id=client_id, status=status, limit=limit)


@app.get("/review-queue")
def review_queue(
    client_id: str | None = None,
    review_status: str = Query(default="pending"),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    return repository.list_review_queue(client_id=client_id, review_status=review_status, limit=limit)


@app.get("/catalog/publishable")
def publishable_catalog() -> dict:
    products = repository.list_publishable_products(default_config.client_id)
    return {
        "client_id": default_config.client_id,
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


@app.get("/products/{product_id}")
def get_product(product_id: str) -> dict:
    product = repository.get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/products")
def create_product(payload: dict[str, Any]) -> dict:
    client_id = payload.get("client_id") or default_config.client_id
    return repository.create_manual_product(client_id=client_id, payload=payload)


@app.patch("/products/{product_id}")
def update_product(product_id: str, payload: dict[str, Any]) -> dict:
    product = repository.update_product(product_id, payload)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.delete("/products/{product_id}")
def delete_product(product_id: str) -> dict:
    deleted = repository.delete_product(product_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"status": "deleted", "product_id": product_id}


@app.get("/runs")
def list_runs(client_id: str | None = None, limit: int = Query(default=50, ge=1, le=200)) -> list[dict]:
    return repository.list_pipeline_runs(client_id=client_id, limit=limit)


@app.post("/pipeline/run")
def run_pipeline() -> dict:
    config = load_client_config(DEFAULT_CONFIG_PATH)
    service = CatalogPipelineService(config, repository=repository)
    return service.run()


@app.post("/products/{product_id}/approve")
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


@app.post("/products/{product_id}/reject")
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


@app.post("/products/{product_id}/request-revision")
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
