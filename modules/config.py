from __future__ import annotations

import json
import os

from dotenv import load_dotenv

from modules.domain import ClientConfig

REQUIRED_CONFIG_KEYS = (
    "client_id",
    "shop_name",
    "company_name",
    "github_token",
    "github_repo",
)


def load_environment() -> None:
    load_dotenv()


def load_client_config(config_path: str) -> ClientConfig:
    with open(config_path, "r", encoding="utf-8") as file:
        raw_config = json.load(file)

    missing_keys = [key for key in REQUIRED_CONFIG_KEYS if key not in raw_config]
    if missing_keys:
        raise ValueError(f"Missing config keys: {', '.join(missing_keys)}")

    raw_config.setdefault("google_sheet_id", "")
    raw_config.setdefault("sheet_name_import", "Import")
    raw_config.setdefault("sheet_name_export", "Export")
    raw_config.setdefault("default_currency", "UAH")
    raw_config.setdefault("source_mode", "hybrid")
    raw_config.setdefault("feed_filename", "feed.xml")
    raw_config.setdefault("database_path", "data/automation.db")
    raw_config.setdefault("import_source", "google_sheets")
    raw_config.setdefault("import_path", "")

    return ClientConfig(**raw_config)


def validate_runtime_requirements(config: ClientConfig) -> list[str]:
    errors: list[str] = []

    if not os.environ.get("ANTHROPIC_API_KEY"):
        errors.append("Missing ANTHROPIC_API_KEY in environment.")

    needs_google_credentials = bool(config.google_sheet_id) or config.import_source == "google_sheets"
    if needs_google_credentials and not os.path.exists("credentials.json"):
        errors.append("Missing credentials.json in project root.")

    return errors
