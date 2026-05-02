from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class ProductStatus(str, Enum):
    NEW = "new"
    IMPORTED = "imported"
    PARSED = "parsed"
    GENERATED = "generated"
    REVIEWED = "reviewed"
    EXPORTED = "exported"
    PUBLISHED = "published"
    ERROR = "error"


class ReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"


@dataclass(slots=True)
class ProductDraft:
    source_id: str
    source_type: str
    source_url: str = ""
    title: str = ""
    raw_description: str = ""
    price: float = 0.0
    currency: str = "UAH"
    image_urls: list[str] = field(default_factory=list)
    brand: str = ""
    category: str = ""
    sku: str = ""
    attributes: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ProductContent:
    title: str
    html_description: str
    short_description: str
    attributes: dict[str, Any] = field(default_factory=dict)
    seo_title: str = ""
    seo_description: str = ""


@dataclass(slots=True)
class CatalogProduct:
    product_id: str
    source: ProductDraft
    status: ProductStatus
    content: ProductContent | None = None
    review_status: ReviewStatus = ReviewStatus.PENDING
    review_note: str = ""
    reviewed_by: str = ""
    reviewed_at: str = ""
    errors: list[str] = field(default_factory=list)

    def to_export_row(self) -> list[str]:
        content_attributes = self.content.attributes if self.content else {}
        return [
            self.product_id,
            self.source.source_url,
            self.content.title if self.content else self.source.title,
            str(self.source.price),
            self.source.image_urls[0] if self.source.image_urls else "",
            self.content.html_description if self.content else "",
            json.dumps(content_attributes, ensure_ascii=False),
            self.status.value,
            self.source.brand,
            self.source.category,
            self.source.sku,
            self.content.short_description if self.content else "",
            self.content.seo_title if self.content else "",
            self.content.seo_description if self.content else "",
            self.review_status.value,
            self.review_note,
            self.reviewed_by,
            self.reviewed_at,
        ]


@dataclass(slots=True)
class ClientConfig:
    client_id: str
    shop_name: str
    company_name: str
    google_sheet_id: str
    sheet_name_import: str
    sheet_name_export: str
    github_token: str
    github_repo: str
    default_currency: str = "UAH"
    source_mode: str = "hybrid"
    feed_filename: str = "feed.xml"
    database_path: str = "data/automation.db"
    import_source: str = "google_sheets"
    import_path: str = ""


@dataclass(slots=True)
class PipelineRun:
    run_id: int | None
    client_id: str
    status: str
    total_products: int = 0
    generated_products: int = 0
    error_message: str = ""
