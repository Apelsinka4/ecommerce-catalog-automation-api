from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime

from modules.domain import CatalogProduct, ClientConfig, PipelineRun, ProductContent, ProductDraft, ProductStatus, ReviewStatus
from modules.storage import ensure_database


class AutomationRepository:
    def __init__(self, database_path: str):
        self.database_path = database_path

    def _connect(self) -> sqlite3.Connection:
        return ensure_database(self.database_path)

    def save_client(self, config: ClientConfig) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO clients (
                    client_id, shop_name, company_name, google_sheet_id, sheet_name_import,
                    sheet_name_export, github_token, github_repo, source_mode, default_currency,
                    feed_filename, import_source, import_path, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(client_id) DO UPDATE SET
                    shop_name=excluded.shop_name,
                    company_name=excluded.company_name,
                    google_sheet_id=excluded.google_sheet_id,
                    sheet_name_import=excluded.sheet_name_import,
                    sheet_name_export=excluded.sheet_name_export,
                    github_token=excluded.github_token,
                    github_repo=excluded.github_repo,
                    source_mode=excluded.source_mode,
                    default_currency=excluded.default_currency,
                    feed_filename=excluded.feed_filename,
                    import_source=excluded.import_source,
                    import_path=excluded.import_path,
                    updated_at=CURRENT_TIMESTAMP
                """,
                (
                    config.client_id,
                    config.shop_name,
                    config.company_name,
                    config.google_sheet_id,
                    config.sheet_name_import,
                    config.sheet_name_export,
                    config.github_token,
                    config.github_repo,
                    config.source_mode,
                    config.default_currency,
                    config.feed_filename,
                    config.import_source,
                    config.import_path,
                ),
            )
            connection.commit()

    def upsert_client_from_payload(self, payload: dict) -> dict:
        existing_config = self.get_client_config(str(payload["client_id"]))
        github_token = str(payload.get("github_token", ""))
        if not github_token and existing_config is not None:
            github_token = existing_config.github_token

        config = ClientConfig(
            client_id=str(payload["client_id"]),
            shop_name=str(payload.get("shop_name", "")),
            company_name=str(payload.get("company_name", "")),
            google_sheet_id=str(payload.get("google_sheet_id", "")),
            sheet_name_import=str(payload.get("sheet_name_import", "Import")),
            sheet_name_export=str(payload.get("sheet_name_export", "Export")),
            github_token=github_token,
            github_repo=str(payload.get("github_repo", "")),
            default_currency=str(payload.get("default_currency", "UAH")),
            source_mode=str(payload.get("source_mode", "hybrid")),
            feed_filename=str(payload.get("feed_filename", "feed.xml")),
            database_path=self.database_path,
            import_source=str(payload.get("import_source", "google_sheets")),
            import_path=str(payload.get("import_path", "")),
        )
        self.save_client(config)
        client = self.get_client(config.client_id)
        if client is None:
            raise RuntimeError("Client was not saved")
        return client

    def create_pipeline_run(self, client_id: str) -> PipelineRun:
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO pipeline_runs (client_id, status) VALUES (?, ?)",
                (client_id, "running"),
            )
            connection.commit()
            return PipelineRun(run_id=int(cursor.lastrowid), client_id=client_id, status="running")

    def finish_pipeline_run(
        self,
        run_id: int,
        status: str,
        total_products: int,
        generated_products: int,
        error_message: str = "",
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE pipeline_runs
                SET status = ?, total_products = ?, generated_products = ?,
                    error_message = ?, finished_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (status, total_products, generated_products, error_message, run_id),
            )
            connection.commit()

    def save_products(self, client_id: str, run_id: int | None, products: list[CatalogProduct]) -> None:
        with self._connect() as connection:
            for product in products:
                connection.execute(
                    """
                    INSERT INTO products (
                        product_id, client_id, run_id, source_id, source_type, source_url, title,
                        raw_description, price, currency, image_urls_json, brand, category, sku,
                        attributes_json, metadata_json, html_description, short_description,
                        seo_title, seo_description, review_status, review_note, reviewed_by, reviewed_at,
                        status, errors_json, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(product_id) DO UPDATE SET
                        client_id=excluded.client_id,
                        run_id=excluded.run_id,
                        source_id=excluded.source_id,
                        source_type=excluded.source_type,
                        source_url=excluded.source_url,
                        title=excluded.title,
                        raw_description=excluded.raw_description,
                        price=excluded.price,
                        currency=excluded.currency,
                        image_urls_json=excluded.image_urls_json,
                        brand=excluded.brand,
                        category=excluded.category,
                        sku=excluded.sku,
                        attributes_json=excluded.attributes_json,
                        metadata_json=excluded.metadata_json,
                        html_description=excluded.html_description,
                        short_description=excluded.short_description,
                        seo_title=excluded.seo_title,
                        seo_description=excluded.seo_description,
                        review_status=excluded.review_status,
                        review_note=excluded.review_note,
                        reviewed_by=excluded.reviewed_by,
                        reviewed_at=excluded.reviewed_at,
                        status=excluded.status,
                        errors_json=excluded.errors_json,
                        updated_at=CURRENT_TIMESTAMP
                    """,
                    self._product_record(client_id, run_id, product),
                )
            connection.commit()

    def list_clients(self) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT client_id, shop_name, company_name, google_sheet_id, sheet_name_import,
                       sheet_name_export, github_repo, source_mode, default_currency,
                       feed_filename, import_source, import_path, created_at, updated_at
                FROM clients
                ORDER BY client_id
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_client(self, client_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT client_id, shop_name, company_name, google_sheet_id, sheet_name_import,
                       sheet_name_export, github_repo, source_mode, default_currency,
                       feed_filename, import_source, import_path, created_at, updated_at
                FROM clients
                WHERE client_id = ?
                """,
                (client_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_client_config(self, client_id: str) -> ClientConfig | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM clients WHERE client_id = ?", (client_id,)).fetchone()
        if row is None:
            return None
        return ClientConfig(
            client_id=row["client_id"],
            shop_name=row["shop_name"],
            company_name=row["company_name"],
            google_sheet_id=row["google_sheet_id"],
            sheet_name_import=row["sheet_name_import"],
            sheet_name_export=row["sheet_name_export"],
            github_token=row["github_token"],
            github_repo=row["github_repo"],
            default_currency=row["default_currency"],
            source_mode=row["source_mode"],
            feed_filename=row["feed_filename"],
            database_path=self.database_path,
            import_source=row["import_source"],
            import_path=row["import_path"],
        )

    def create_pipeline_job(self, client_id: str) -> dict:
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO pipeline_jobs (client_id, status) VALUES (?, ?)",
                (client_id, "queued"),
            )
            connection.commit()
            job_id = int(cursor.lastrowid)
        job = self.get_pipeline_job(job_id)
        if job is None:
            raise RuntimeError("Pipeline job was not created")
        return job

    def start_pipeline_job(self, job_id: int) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE pipeline_jobs SET status = ?, started_at = CURRENT_TIMESTAMP WHERE id = ?",
                ("running", job_id),
            )
            connection.commit()

    def finish_pipeline_job(self, job_id: int, status: str, summary: dict | None = None, error_message: str = "") -> None:
        summary = summary or {}
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE pipeline_jobs
                SET status = ?, run_id = ?, summary_json = ?, error_message = ?, finished_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    status,
                    summary.get("run_id"),
                    json.dumps(summary, ensure_ascii=False),
                    error_message,
                    job_id,
                ),
            )
            connection.commit()

    def get_pipeline_job(self, job_id: int) -> dict | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM pipeline_jobs WHERE id = ?", (job_id,)).fetchone()
        if row is None:
            return None
        return self._job_row(row)

    def list_pipeline_jobs(self, client_id: str | None = None, limit: int = 50) -> list[dict]:
        query = "SELECT * FROM pipeline_jobs WHERE 1=1"
        params: list[object] = []
        if client_id:
            query += " AND client_id = ?"
            params.append(client_id)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._job_row(row) for row in rows]

    def list_products(self, client_id: str | None = None, status: str | None = None, limit: int = 100) -> list[dict]:
        query = """
            SELECT product_id, client_id, run_id, title, price, currency, brand, category, sku,
                   status, review_status, source_type, source_url, updated_at
            FROM products
            WHERE 1=1
        """
        params: list[object] = []
        if client_id:
            query += " AND client_id = ?"
            params.append(client_id)
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY updated_at DESC LIMIT ?"
        params.append(limit)
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def list_review_queue(self, client_id: str | None = None, review_status: str = "pending", limit: int = 100) -> list[dict]:
        query = """
            SELECT product_id, client_id, title, brand, category, sku, status, review_status,
                   updated_at, reviewed_at
            FROM products
            WHERE review_status = ?
        """
        params: list[object] = [review_status]
        if client_id:
            query += " AND client_id = ?"
            params.append(client_id)
        query += " ORDER BY updated_at DESC LIMIT ?"
        params.append(limit)
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def list_publishable_products(self, client_id: str) -> list[CatalogProduct]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM products
                WHERE client_id = ? AND review_status = 'approved'
                ORDER BY updated_at DESC
                """,
                (client_id,),
            ).fetchall()
        return [self._row_to_catalog_product(row) for row in rows]

    def get_product(self, product_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM products WHERE product_id = ?", (product_id,)).fetchone()
        if row is None:
            return None
        data = dict(row)
        for key in ("image_urls_json", "attributes_json", "metadata_json", "errors_json"):
            data[key] = json.loads(data[key])
        return data

    def list_pipeline_runs(self, client_id: str | None = None, limit: int = 50) -> list[dict]:
        query = """
            SELECT id, client_id, status, total_products, generated_products, error_message, created_at, finished_at
            FROM pipeline_runs
            WHERE 1=1
        """
        params: list[object] = []
        if client_id:
            query += " AND client_id = ?"
            params.append(client_id)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def create_manual_product(self, client_id: str, payload: dict) -> dict:
        product_id = str(payload.get("product_id") or payload.get("sku") or f"manual-{int(datetime.now(UTC).timestamp())}")
        image_urls = payload.get("image_urls", [])
        if isinstance(image_urls, str):
            image_urls = [image_urls] if image_urls else []
        attributes = payload.get("attributes", {})
        if isinstance(attributes, str):
            try:
                attributes = json.loads(attributes)
            except json.JSONDecodeError:
                attributes = {}

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO products (
                    product_id, client_id, run_id, source_id, source_type, source_url, title,
                    raw_description, price, currency, image_urls_json, brand, category, sku,
                    attributes_json, metadata_json, html_description, short_description,
                    seo_title, seo_description, review_status, review_note, reviewed_by, reviewed_at,
                    status, errors_json, updated_at
                ) VALUES (?, ?, NULL, ?, 'manual', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '{}', ?, ?, ?, ?, ?, '', '', '', ?, '[]', CURRENT_TIMESTAMP)
                """,
                (
                    product_id,
                    client_id,
                    payload.get("source_id", product_id),
                    payload.get("source_url", ""),
                    payload.get("title", ""),
                    payload.get("raw_description", ""),
                    float(payload.get("price", 0) or 0),
                    payload.get("currency", "UAH"),
                    json.dumps(image_urls, ensure_ascii=False),
                    payload.get("brand", ""),
                    payload.get("category", ""),
                    payload.get("sku", ""),
                    json.dumps(attributes, ensure_ascii=False),
                    payload.get("html_description", ""),
                    payload.get("short_description", ""),
                    payload.get("seo_title", ""),
                    payload.get("seo_description", ""),
                    payload.get("review_status", "pending"),
                    payload.get("status", "reviewed"),
                ),
            )
            connection.commit()
        return self.get_product(product_id)

    def update_product(self, product_id: str, payload: dict) -> dict | None:
        current = self.get_product(product_id)
        if current is None:
            return None

        allowed_fields = {
            "source_url": "source_url",
            "title": "title",
            "raw_description": "raw_description",
            "price": "price",
            "currency": "currency",
            "brand": "brand",
            "category": "category",
            "sku": "sku",
            "html_description": "html_description",
            "short_description": "short_description",
            "seo_title": "seo_title",
            "seo_description": "seo_description",
            "status": "status",
            "review_status": "review_status",
            "review_note": "review_note",
            "reviewed_by": "reviewed_by",
            "reviewed_at": "reviewed_at",
        }

        updates: list[str] = []
        params: list[object] = []
        for field_name, column_name in allowed_fields.items():
            if field_name in payload:
                updates.append(f"{column_name} = ?")
                params.append(payload[field_name])

        if "image_urls" in payload:
            updates.append("image_urls_json = ?")
            params.append(json.dumps(payload["image_urls"], ensure_ascii=False))
        if "attributes" in payload:
            updates.append("attributes_json = ?")
            params.append(json.dumps(payload["attributes"], ensure_ascii=False))
        if "metadata" in payload:
            updates.append("metadata_json = ?")
            params.append(json.dumps(payload["metadata"], ensure_ascii=False))

        if not updates:
            return current

        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(product_id)

        with self._connect() as connection:
            connection.execute(f"UPDATE products SET {', '.join(updates)} WHERE product_id = ?", params)
            connection.commit()
        return self.get_product(product_id)

    def delete_product(self, product_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM products WHERE product_id = ?", (product_id,))
            connection.commit()
            return cursor.rowcount > 0

    def review_product(
        self,
        product_id: str,
        review_status: ReviewStatus | str,
        reviewer: str,
        note: str = "",
    ) -> dict | None:
        review_value = review_status.value if isinstance(review_status, ReviewStatus) else str(review_status)
        reviewed_at = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE products
                SET review_status = ?, review_note = ?, reviewed_by = ?, reviewed_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE product_id = ?
                """,
                (review_value, note, reviewer, reviewed_at, product_id),
            )
            connection.commit()
            if cursor.rowcount == 0:
                return None
        return self.get_product(product_id)

    def _product_record(self, client_id: str, run_id: int | None, product: CatalogProduct) -> tuple:
        content = product.content or ProductContent(title=product.source.title, html_description="", short_description="")
        source = product.source
        return (
            product.product_id,
            client_id,
            run_id,
            source.source_id,
            source.source_type,
            source.source_url,
            content.title or source.title,
            source.raw_description,
            source.price,
            source.currency,
            json.dumps(source.image_urls, ensure_ascii=False),
            source.brand,
            source.category,
            source.sku,
            json.dumps(content.attributes, ensure_ascii=False),
            json.dumps(source.metadata, ensure_ascii=False),
            content.html_description,
            content.short_description,
            content.seo_title,
            content.seo_description,
            product.review_status.value if isinstance(product.review_status, ReviewStatus) else str(product.review_status),
            product.review_note,
            product.reviewed_by,
            product.reviewed_at,
            product.status.value if isinstance(product.status, ProductStatus) else str(product.status),
            json.dumps(product.errors, ensure_ascii=False),
        )

    def _row_to_catalog_product(self, row: sqlite3.Row) -> CatalogProduct:
        image_urls = json.loads(row["image_urls_json"])
        attributes = json.loads(row["attributes_json"])
        metadata = json.loads(row["metadata_json"])
        errors = json.loads(row["errors_json"])

        draft = ProductDraft(
            source_id=row["source_id"],
            source_type=row["source_type"],
            source_url=row["source_url"],
            title=row["title"],
            raw_description=row["raw_description"],
            price=row["price"],
            currency=row["currency"],
            image_urls=image_urls,
            brand=row["brand"],
            category=row["category"],
            sku=row["sku"],
            attributes=attributes,
            metadata=metadata,
        )
        content = ProductContent(
            title=row["title"],
            html_description=row["html_description"],
            short_description=row["short_description"],
            attributes=attributes,
            seo_title=row["seo_title"],
            seo_description=row["seo_description"],
        )
        return CatalogProduct(
            product_id=row["product_id"],
            source=draft,
            status=ProductStatus(row["status"]),
            content=content,
            review_status=ReviewStatus(row["review_status"]),
            review_note=row["review_note"],
            reviewed_by=row["reviewed_by"],
            reviewed_at=row["reviewed_at"],
            errors=errors,
        )

    def _job_row(self, row: sqlite3.Row) -> dict:
        data = dict(row)
        data["summary"] = json.loads(data.pop("summary_json") or "{}")
        return data
