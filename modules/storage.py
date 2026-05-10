from __future__ import annotations

import os
import sqlite3


def ensure_database(database_path: str) -> sqlite3.Connection:
    directory = os.path.dirname(database_path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    _initialize_schema(connection)
    return connection


def _initialize_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS clients (
            client_id TEXT PRIMARY KEY,
            shop_name TEXT NOT NULL,
            company_name TEXT NOT NULL,
            google_sheet_id TEXT NOT NULL,
            sheet_name_import TEXT NOT NULL,
            sheet_name_export TEXT NOT NULL,
            github_token TEXT NOT NULL DEFAULT '',
            github_repo TEXT NOT NULL,
            source_mode TEXT NOT NULL,
            default_currency TEXT NOT NULL,
            feed_filename TEXT NOT NULL,
            import_source TEXT NOT NULL DEFAULT 'google_sheets',
            import_path TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS pipeline_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id TEXT NOT NULL,
            status TEXT NOT NULL,
            total_products INTEGER NOT NULL DEFAULT 0,
            generated_products INTEGER NOT NULL DEFAULT 0,
            error_message TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            finished_at TEXT,
            FOREIGN KEY (client_id) REFERENCES clients(client_id)
        );

        CREATE TABLE IF NOT EXISTS pipeline_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id TEXT NOT NULL,
            status TEXT NOT NULL,
            run_id INTEGER,
            summary_json TEXT NOT NULL DEFAULT '{}',
            error_message TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            started_at TEXT,
            finished_at TEXT,
            FOREIGN KEY (client_id) REFERENCES clients(client_id),
            FOREIGN KEY (run_id) REFERENCES pipeline_runs(id)
        );

        CREATE TABLE IF NOT EXISTS products (
            product_id TEXT PRIMARY KEY,
            client_id TEXT NOT NULL,
            run_id INTEGER,
            source_id TEXT NOT NULL,
            source_type TEXT NOT NULL,
            source_url TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL DEFAULT '',
            raw_description TEXT NOT NULL DEFAULT '',
            price REAL NOT NULL DEFAULT 0,
            currency TEXT NOT NULL DEFAULT 'UAH',
            image_urls_json TEXT NOT NULL DEFAULT '[]',
            brand TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT '',
            sku TEXT NOT NULL DEFAULT '',
            attributes_json TEXT NOT NULL DEFAULT '{}',
            metadata_json TEXT NOT NULL DEFAULT '{}',
            html_description TEXT NOT NULL DEFAULT '',
            short_description TEXT NOT NULL DEFAULT '',
            seo_title TEXT NOT NULL DEFAULT '',
            seo_description TEXT NOT NULL DEFAULT '',
            review_status TEXT NOT NULL DEFAULT 'pending',
            review_note TEXT NOT NULL DEFAULT '',
            reviewed_by TEXT NOT NULL DEFAULT '',
            reviewed_at TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL,
            errors_json TEXT NOT NULL DEFAULT '[]',
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients(client_id),
            FOREIGN KEY (run_id) REFERENCES pipeline_runs(id)
        );
        """
    )
    _ensure_column(connection, "clients", "github_token", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(connection, "clients", "import_source", "TEXT NOT NULL DEFAULT 'google_sheets'")
    _ensure_column(connection, "clients", "import_path", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(connection, "products", "review_status", "TEXT NOT NULL DEFAULT 'pending'")
    _ensure_column(connection, "products", "review_note", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(connection, "products", "reviewed_by", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(connection, "products", "reviewed_at", "TEXT NOT NULL DEFAULT ''")
    connection.commit()


def _ensure_column(connection: sqlite3.Connection, table_name: str, column_name: str, definition: str) -> None:
    existing_columns = {
        row["name"]
        for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
    if column_name not in existing_columns:
        connection.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")
