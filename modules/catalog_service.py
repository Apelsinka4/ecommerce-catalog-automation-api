from __future__ import annotations

import json
import logging
import time

from modules.ai_processor import generate_content
from modules.domain import CatalogProduct, ClientConfig, ProductContent, ProductDraft, ProductStatus
from modules.github_sync import sync_feed_to_github
from modules.gsheets_api import EXPORT_HEADER, replace_export_data
from modules.parser import parse_donor_url
from modules.repository import AutomationRepository
from modules.sources import load_product_drafts
from modules.xml_generator import generate_yml

logger = logging.getLogger(__name__)


class CatalogPipelineService:
    def __init__(self, config: ClientConfig, repository: AutomationRepository | None = None):
        self.config = config
        self.repository = repository

    def run(self) -> dict:
        run_id: int | None = None
        processed_products: list[CatalogProduct] = []
        try:
            if self.repository:
                self.repository.save_client(self.config)
                pipeline_run = self.repository.create_pipeline_run(self.config.client_id)
                run_id = pipeline_run.run_id

            drafts = self._load_drafts()
            if not drafts:
                logger.warning("[PIPELINE] No product drafts found.")
                return {
                    "status": "empty",
                    "total_products": 0,
                    "generated_products": 0,
                    "publishable_products": 0,
                }

            for idx, draft in enumerate(drafts):
                processed_products.append(self._process_draft(draft, idx))

            if self.repository:
                self.repository.save_products(self.config.client_id, run_id, processed_products)

            generated_products = [product for product in processed_products if product.status == ProductStatus.GENERATED]
            publishable_products = self.repository.list_publishable_products(self.config.client_id) if self.repository else []

            self._sync_publishable_outputs(publishable_products)

            summary = {
                "status": "completed",
                "total_products": len(processed_products),
                "generated_products": len(generated_products),
                "publishable_products": len(publishable_products),
                "run_id": run_id,
            }
            if self.repository and run_id is not None:
                self.repository.finish_pipeline_run(
                    run_id,
                    summary["status"],
                    summary["total_products"],
                    summary["generated_products"],
                )
            return summary
        except Exception as exc:
            logger.error(f"[PIPELINE] Pipeline failed: {exc}")
            if self.repository and run_id is not None:
                self.repository.save_products(self.config.client_id, run_id, processed_products)
                self.repository.finish_pipeline_run(
                    run_id,
                    "failed",
                    len(processed_products),
                    len([p for p in processed_products if p.status == ProductStatus.GENERATED]),
                    str(exc),
                )
            raise

    def _load_drafts(self) -> list[ProductDraft]:
        return load_product_drafts(self.config)

    def _process_draft(self, draft: ProductDraft, index: int) -> CatalogProduct:
        product_id = draft.sku or f"{int(time.time() * 1000) + index}"
        product = CatalogProduct(product_id=product_id, source=draft, status=ProductStatus.IMPORTED)

        try:
            if draft.source_url and (not draft.title or not draft.raw_description):
                parsed = parse_donor_url(draft.source_url)
                draft.title = draft.title or parsed.get("name", "")
                draft.raw_description = draft.raw_description or parsed.get("description", "")
                draft.price = draft.price or parsed.get("price", 0.0)
                if not draft.image_urls and parsed.get("photo_url"):
                    draft.image_urls = [parsed["photo_url"]]
                product.status = ProductStatus.PARSED

            ai_result = generate_content(
                {
                    "name": draft.title,
                    "description": draft.raw_description,
                    "brand": draft.brand,
                    "category": draft.category,
                    "attributes": draft.attributes,
                }
            )

            product.content = ProductContent(
                title=ai_result.get("title") or draft.title,
                html_description=ai_result.get("html_description", ""),
                short_description=ai_result.get("short_description", ""),
                attributes=_normalize_attributes(ai_result.get("parameters", {})),
                seo_title=ai_result.get("seo_title", ""),
                seo_description=ai_result.get("seo_description", ""),
            )
            product.status = ProductStatus.GENERATED
        except Exception as exc:
            logger.error(f"[PIPELINE] Failed to process {draft.source_id}: {exc}")
            product.status = ProductStatus.ERROR
            product.errors.append(str(exc))

        return product

    def _sync_publishable_outputs(self, publishable_products: list[CatalogProduct]) -> None:
        if self.config.google_sheet_id and self.config.sheet_name_export:
            export_rows = EXPORT_HEADER + [product.to_export_row() for product in publishable_products]
            replace_export_data(
                self.config.google_sheet_id,
                self.config.sheet_name_export,
                export_rows,
            )

        xml_content = generate_yml(self.config, publishable_products)
        sync_feed_to_github(
            self.config.github_token,
            self.config.github_repo,
            xml_content,
            file_path=self.config.feed_filename,
        )


def _normalize_attributes(value: object) -> dict:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return {}
    return {}
