import logging
import os
from typing import Any, List

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
CREDENTIALS_FILE = "credentials.json"
EXPORT_HEADER = [[
    "product_id",
    "source_url",
    "title",
    "price",
    "image_url",
    "html_description",
    "parameters",
    "status",
    "brand",
    "category",
    "sku",
    "short_description",
    "seo_title",
    "seo_description",
    "review_status",
    "review_note",
    "reviewed_by",
    "reviewed_at",
]]


def get_sheets_service():
    if not os.path.exists(CREDENTIALS_FILE):
        logger.error(f"[GSheets] Missing service account file: {CREDENTIALS_FILE}")
        return None

    try:
        credentials = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=SCOPES)
        return build("sheets", "v4", credentials=credentials)
    except Exception as exc:
        logger.error(f"[GSheets] Failed to create Google Sheets service: {exc}")
        return None


def read_import_data(sheet_id: str, tab_name: str) -> List[List[Any]]:
    logger.info(f"[GSheets] Reading data from tab: {tab_name}")
    service = get_sheets_service()
    if not service:
        return []

    try:
        result = (
            service.spreadsheets()
            .values()
            .get(spreadsheetId=sheet_id, range=f"{tab_name}!A:Z")
            .execute()
        )
        values = result.get("values", [])
        logger.info(f"[GSheets] Loaded {len(values)} rows from {tab_name}")
        return values
    except Exception as exc:
        logger.error(f"[GSheets] Failed to read from sheet: {exc}")
        return []


def replace_export_data(sheet_id: str, tab_name: str, values: List[List[Any]]) -> bool:
    logger.info(f"[GSheets] Replacing full content of tab: {tab_name}")
    service = get_sheets_service()
    if not service:
        return False

    try:
        service.spreadsheets().values().clear(
            spreadsheetId=sheet_id,
            range=f"{tab_name}!A:Z",
            body={},
        ).execute()

        service.spreadsheets().values().update(
            spreadsheetId=sheet_id,
            range=f"{tab_name}!A1",
            valueInputOption="RAW",
            body={"values": values},
        ).execute()
        logger.info(f"[GSheets] Tab {tab_name} successfully synchronized")
        return True
    except Exception as exc:
        logger.error(f"[GSheets] Failed to replace export data: {exc}")
        return False
