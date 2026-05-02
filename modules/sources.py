from __future__ import annotations

import csv
import logging
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from modules.domain import ClientConfig, ProductDraft
from modules.gsheets_api import read_import_data

logger = logging.getLogger(__name__)


def load_product_drafts(config: ClientConfig) -> list[ProductDraft]:
    source = config.import_source.strip().lower()

    if source == "google_sheets":
        rows = read_import_data(config.google_sheet_id, config.sheet_name_import)
        return build_drafts_from_rows(rows, default_currency=config.default_currency, source_name="google_sheets")

    if source == "csv":
        rows = load_csv_rows(config.import_path)
        return build_drafts_from_rows(rows, default_currency=config.default_currency, source_name="csv")

    if source == "xml":
        return load_xml_drafts(config.import_path, default_currency=config.default_currency)

    raise ValueError(f"Unsupported import_source: {config.import_source}")


def load_csv_rows(import_path: str) -> list[list[Any]]:
    path = Path(import_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {import_path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        rows = [row for row in reader]

    logger.info(f"[SOURCE] Loaded {len(rows)} CSV rows from {import_path}")
    return rows


def load_xml_drafts(import_path: str, default_currency: str = "UAH") -> list[ProductDraft]:
    path = Path(import_path)
    if not path.exists():
        raise FileNotFoundError(f"XML file not found: {import_path}")

    tree = ET.parse(path)
    root = tree.getroot()

    product_nodes = root.findall(".//offer")
    if not product_nodes:
        product_nodes = root.findall(".//item")
    if not product_nodes:
        product_nodes = root.findall(".//product")

    drafts: list[ProductDraft] = []
    for idx, node in enumerate(product_nodes, start=1):
        title = _first_text(node, ("name", "title"))
        description = _first_text(node, ("description", "summary"))
        price = _as_float(_first_text(node, ("price",)))
        image_url = _first_text(node, ("picture", "image", "image_url"))
        brand = _first_text(node, ("vendor", "brand"))
        category = _first_text(node, ("category", "category_name"))
        sku = node.attrib.get("id", "") or _first_text(node, ("sku", "article", "id"))
        source_url = _first_text(node, ("url", "link"))

        attributes = {}
        for param in node.findall(".//param"):
            param_name = param.attrib.get("name", "").strip()
            if param_name:
                attributes[param_name] = (param.text or "").strip()

        source_id = sku or f"xml-{idx}"
        image_urls = [image_url] if image_url else []
        drafts.append(
            ProductDraft(
                source_id=source_id,
                source_type="xml",
                source_url=source_url,
                title=title,
                raw_description=description,
                price=price,
                currency=default_currency,
                image_urls=image_urls,
                brand=brand,
                category=category,
                sku=sku,
                attributes=attributes,
                metadata={"xml_index": idx, "import_path": import_path},
            )
        )

    logger.info(f"[SOURCE] Built {len(drafts)} product drafts from XML: {import_path}")
    return drafts


def build_drafts_from_rows(
    rows: list[list[Any]],
    default_currency: str = "UAH",
    source_name: str = "rows",
) -> list[ProductDraft]:
    if not rows:
        return []

    header = _normalize_headers(rows[0])
    has_header = any(key in header for key in ("url", "title", "name", "description", "sku"))
    data_rows = rows[1:] if has_header else rows
    header_map = {name: idx for idx, name in enumerate(header)} if has_header else {}

    drafts: list[ProductDraft] = []
    for idx, row in enumerate(data_rows, start=1):
        if not row:
            continue

        url = _get_field(row, header_map, ("url", "source_url"), fallback_index=0)
        status = _get_field(row, header_map, ("status",), fallback_index=1).lower().strip()
        if status == "done":
            continue

        title = _get_field(row, header_map, ("title", "name"), fallback_index=2)
        description = _get_field(row, header_map, ("description", "raw_description"), fallback_index=3)
        price = _as_float(_get_field(row, header_map, ("price",), fallback_index=4))
        image_url = _get_field(row, header_map, ("image_url", "photo_url", "image"), fallback_index=5)
        brand = _get_field(row, header_map, ("brand",), fallback_index=6)
        category = _get_field(row, header_map, ("category",), fallback_index=7)
        sku = _get_field(row, header_map, ("sku", "article"), fallback_index=8)

        source_type = "url" if url else "manual"
        if source_name == "csv":
            source_type = "csv"
        source_id = sku or f"{source_name}-row-{idx}"

        drafts.append(
            ProductDraft(
                source_id=source_id,
                source_type=source_type,
                source_url=url,
                title=title,
                raw_description=description,
                price=price,
                currency=default_currency,
                image_urls=[image_url] if image_url else [],
                brand=brand,
                category=category,
                sku=sku,
                metadata={"source_name": source_name, "row_number": idx + (1 if has_header else 0)},
            )
        )

    logger.info(f"[SOURCE] Built {len(drafts)} product drafts from {source_name}.")
    return drafts


def _normalize_headers(row: list[Any]) -> list[str]:
    return [str(value).strip().lower() for value in row]


def _as_float(value: Any) -> float:
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return 0.0


def _get_field(
    row: list[Any],
    header_map: dict[str, int],
    names: tuple[str, ...],
    fallback_index: int | None = None,
) -> str:
    for name in names:
        if name in header_map and header_map[name] < len(row):
            return str(row[header_map[name]]).strip()

    if fallback_index is not None and fallback_index < len(row):
        return str(row[fallback_index]).strip()

    return ""


def _first_text(node: ET.Element, names: tuple[str, ...]) -> str:
    for name in names:
        child = node.find(name)
        if child is not None and child.text:
            return child.text.strip()
    return ""
