import logging
import time
import xml.etree.ElementTree as ET
from typing import Iterable

from modules.domain import CatalogProduct

logger = logging.getLogger(__name__)


def setup_cdata_support() -> None:
    original_serialize_xml = ET._serialize_xml

    def _serialize_xml(write, elem, qnames, namespaces, short_empty_elements, **kwargs):
        if elem.tag == "![CDATA[":
            write(f"<![CDATA[{elem.text}]]>")
            if elem.tail:
                write(ET._escape_cdata(elem.tail))
            return
        return original_serialize_xml(write, elem, qnames, namespaces, short_empty_elements, **kwargs)

    ET._serialize_xml = ET._serialize["xml"] = _serialize_xml


setup_cdata_support()


def cdata(text: str) -> ET.Element:
    element = ET.Element("![CDATA[")
    element.text = text
    return element


def generate_yml(client_config, products: Iterable[CatalogProduct]) -> str:
    logger.info("[XML] Building YML feed")

    yml_catalog = ET.Element("yml_catalog", date=time.strftime("%Y-%m-%d %H:%M"))
    shop = ET.SubElement(yml_catalog, "shop")

    ET.SubElement(shop, "name").text = client_config.shop_name
    ET.SubElement(shop, "company").text = client_config.company_name

    currencies = ET.SubElement(shop, "currencies")
    ET.SubElement(currencies, "currency", id=client_config.default_currency, rate="1")

    categories = ET.SubElement(shop, "categories")
    ET.SubElement(categories, "category", id="1").text = "Products"

    offers = ET.SubElement(shop, "offers")
    valid_count = 0

    for product in products:
        if not product.content:
            continue

        offer = ET.SubElement(offers, "offer", id=product.product_id, available="true")

        name_node = ET.SubElement(offer, "name")
        name_node.append(cdata(product.content.title or product.source.title or "Product"))

        ET.SubElement(offer, "price").text = str(product.source.price)
        ET.SubElement(offer, "currencyId").text = product.source.currency
        ET.SubElement(offer, "categoryId").text = "1"

        if product.source.source_url:
            ET.SubElement(offer, "url").text = product.source.source_url
        if product.source.image_urls:
            ET.SubElement(offer, "picture").text = product.source.image_urls[0]
        if product.source.brand:
            ET.SubElement(offer, "vendor").text = product.source.brand

        desc_node = ET.SubElement(offer, "description")
        desc_node.append(cdata(product.content.html_description))

        for key, value in product.content.attributes.items():
            param_elem = ET.SubElement(offer, "param", name=str(key))
            param_elem.text = str(value)

        valid_count += 1

    xml_str = ET.tostring(yml_catalog, encoding="utf-8").decode("utf-8")
    final_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE yml_catalog SYSTEM "shops.dtd">\n{xml_str}'
    logger.info(f"[XML] Generated {valid_count} publishable offers")
    return final_xml
