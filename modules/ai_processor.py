import json
import logging
import os
from typing import Any, Dict

import anthropic

logger = logging.getLogger(__name__)

CLAUDE_MODEL = "claude-3-5-sonnet-latest"


def get_anthropic_client() -> anthropic.Anthropic | None:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        logger.error("[AI] ANTHROPIC_API_KEY is missing.")
        return None
    return anthropic.Anthropic(api_key=api_key)


def generate_content(product_data: Dict[str, Any]) -> Dict[str, Any]:
    name = product_data.get("name")
    description = product_data.get("description")
    brand = product_data.get("brand", "")
    category = product_data.get("category", "")
    attributes = product_data.get("attributes", {})

    logger.info(f"[AI] Generating e-commerce content with Claude for product: {name}")

    if not name or not description:
        logger.warning(f"[AI] Not enough product data to generate content: {name}")
        return _fallback_payload(name=name)

    client = get_anthropic_client()
    if client is None:
        return _fallback_payload(name=name)

    system_prompt = (
        "You are a senior e-commerce content specialist. "
        "Return ONLY valid JSON with no markdown, no code fences, and no explanations. "
        "The JSON must match this structure exactly: "
        "{"
        "\"title\": \"<string>\", "
        "\"short_description\": \"<string>\", "
        "\"html_description\": \"<string>\", "
        "\"parameters\": {\"<key>\": \"<value>\"}, "
        "\"seo_title\": \"<string>\", "
        "\"seo_description\": \"<string>\""
        "} "
        "Rules: "
        "1. title must be clean and suitable for a product card. "
        "2. short_description must be one short sales-focused paragraph. "
        "3. html_description must contain clean HTML using only <h3>, <p>, <ul>, <li>, <strong>. "
        "4. parameters must contain flat product attributes. "
        "5. seo_title and seo_description must be concise and useful for e-commerce SEO. "
        "6. Translate all output into Ukrainian."
    )

    user_prompt = (
        f"Product title: {name}\n"
        f"Brand: {brand}\n"
        f"Category: {category}\n"
        f"Known attributes: {json.dumps(attributes, ensure_ascii=False)}\n"
        f"Raw description: {description}"
    )

    result_content = ""

    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=2048,
            temperature=0.4,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )

        result_content = response.content[0].text.strip()
        logger.debug(f"[AI] Raw Claude response: {result_content}")

        if result_content.startswith("```json"):
            result_content = result_content[7:-3]
        elif result_content.startswith("```"):
            result_content = result_content[3:-3]

        parsed_json = json.loads(result_content.strip())
        logger.info(
            f"[AI] Claude generated content with {len(parsed_json.get('parameters', {}))} parameters."
        )
        return parsed_json

    except json.JSONDecodeError as e:
        logger.error(f"[AI] Claude returned invalid JSON: {e}. Response: {result_content}")
    except Exception as e:
        logger.error(f"[AI] Claude API request failed: {e}")

    return _fallback_payload(name=name)


def _fallback_payload(name: str = "") -> Dict[str, Any]:
    return {
        "title": name or "Product",
        "short_description": "Product description will be updated after processing.",
        "html_description": "<p>Product description is being prepared.</p>",
        "parameters": {},
        "seo_title": name or "Product",
        "seo_description": "Product description will be added after processing.",
    }
