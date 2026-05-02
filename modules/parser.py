import logging
import re
from typing import Any, Dict

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def clean_price(price_str: str) -> float:
    cleaned = re.sub(r"[^\d\.,]", "", str(price_str).replace("\\xa0", ""))
    cleaned = cleaned.replace(",", ".")

    try:
        return float(cleaned)
    except ValueError:
        logger.warning(f"[PARSER] Could not parse price: {price_str}")
        return 0.0


def parse_donor_url(url: str) -> Dict[str, Any]:
    logger.info(f"[PARSER] Loading product data from URL: {url}")
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        name_tag = soup.find("h1")
        name = name_tag.text.strip() if name_tag else "Product"

        price = 0.0
        price_tags = soup.find_all(string=re.compile(r"\d+.*(\u0433\u0440\u043d|\u20b4|uah)", re.I))
        for tag in price_tags:
            text_value = tag if isinstance(tag, str) else tag.text
            price = clean_price(text_value)
            if price > 0:
                break

        if price == 0.0:
            price_div = soup.find(class_=re.compile(r"price", re.I))
            if price_div:
                price = clean_price(price_div.get_text(" ", strip=True))

        desc_div = soup.find("div", class_=re.compile(r"desc|description|product", re.I))
        description = desc_div.get_text(" ", strip=True) if desc_div else "Description is missing."

        image_urls = []
        for img in soup.find_all("img"):
            src = img.get("src")
            if src and ("product" in src.lower() or "upload" in src.lower()):
                image_urls.append(src)

        if not image_urls:
            for img in soup.find_all("img"):
                src = img.get("src")
                if src:
                    image_urls.append(src)

        photo_url = image_urls[0] if image_urls else ""

        extracted = {
            "name": name,
            "description": description,
            "photo_url": photo_url,
            "image_urls": image_urls,
            "price": price,
            "source_type": "url",
        }

        logger.info(f"[PARSER] Parsed product: {name} | price: {price}")
        return extracted
    except requests.exceptions.RequestException as e:
        logger.error(f"[PARSER] Failed to load page {url}: {e}")
    except Exception as e:
        logger.error(f"[PARSER] Unexpected parsing error for {url}: {e}")

    return {
        "name": "",
        "description": "",
        "photo_url": "",
        "image_urls": [],
        "price": 0.0,
        "source_type": "url",
    }
