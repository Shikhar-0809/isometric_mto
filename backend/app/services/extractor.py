import base64
import json
import logging
import os
from pathlib import Path

from typing import Any

import httpx
from google import genai
from google.genai import types
from openai import APITimeoutError, OpenAI
logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
_SCHEMA_PATH = Path(__file__).parent.parent / "schemas" / "mto_schema.json"
with open(_SCHEMA_PATH) as f:
    MTO_SCHEMA = json.load(f)
MODEL_NAME = "gemini-2.5-flash"


def _load_prompt(filename: str) -> str:
    return (PROMPTS_DIR / filename).read_text(encoding="utf-8")


def _normalize_parsed_json(result: Any) -> Any:
    if isinstance(result, list):
        return {"items": result}

    if isinstance(result, dict):
        items = result.get("items")
        if isinstance(items, list):
            return result

        list_values = [value for value in result.values() if isinstance(value, list)]
        if list_values:
            longest = max(list_values, key=len)
            return {**result, "items": longest}

    return result


def _parse_json_response(raw: str) -> Any:
    text = raw.strip()
    # Try direct parse first
    try:
        return _normalize_parsed_json(json.loads(text))
    except json.JSONDecodeError:
        pass

    # Salvage truncated JSON array
    if text.startswith("["):
        # Find the last complete object (ends with })
        last_brace = text.rfind("}")
        if last_brace != -1:
            salvaged = text[: last_brace + 1] + "]"
            try:
                result = json.loads(salvaged)
                logger.warning(f"Salvaged truncated JSON array: kept {len(result)} items")
                return _normalize_parsed_json(result)
            except json.JSONDecodeError:
                pass

    # Salvage truncated JSON object
    if text.startswith("{"):
        last_brace = text.rfind("}")
        if last_brace != -1:
            salvaged = text[: last_brace + 1]
            try:
                result = json.loads(salvaged)
                logger.warning("Salvaged truncated JSON object")
                return _normalize_parsed_json(result)
            except json.JSONDecodeError:
                pass

    logger.error(f"Could not parse Gemini response (first 500): {text[:500]}")
    raise ValueError("AI returned an invalid JSON response.")


def _call_gemini(prompt_text: str, image_bytes: bytes) -> dict:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")

    try:
        client = genai.Client(
            api_key=os.getenv("GEMINI_API_KEY"),
            http_options={"timeout": 120},
        )
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
                prompt_text,
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=MTO_SCHEMA,
                temperature=0.1,
                max_output_tokens=8192,
            ),
        )
        raw_text = response.text or ""
    except httpx.TimeoutException as exc:
        raise TimeoutError("Gemini API timed out.") from exc
    except Exception as exc:
        raise RuntimeError(f"Gemini API request failed — {exc}") from exc

    return _parse_json_response(raw_text)


def _merge_metadata_and_bom(result_meta: Any, result_bom: Any) -> dict:
    if isinstance(result_meta, dict):
        meta = (
            result_meta.get("drawing_meta")
            or result_meta.get("title_block_metadata")
            or result_meta.get("metadata")
            or {}
        )
    else:
        meta = {}

    if isinstance(result_bom, list):
        items = result_bom
    elif isinstance(result_bom, dict):
        items = result_bom.get("items") or result_bom.get("bill_of_materials") or []
    else:
        items = []

    return {"drawing_meta": meta, "items": items}


def extract_metadata_and_bom(image_bytes: bytes) -> dict:
    """Pass 1: title block + BOM table (split into metadata + BOM)."""
    prompt_meta = _load_prompt("pass1a_metadata.txt")
    prompt_bom = _load_prompt("pass1b_bom.txt")
    result_meta = _call_gemini(prompt_meta, image_bytes)
    result_bom = _call_gemini(prompt_bom, image_bytes)
    return _merge_metadata_and_bom(result_meta, result_bom)


def _merge_route_results(result_a: Any, result_b: Any) -> dict:
    items_a = result_a if isinstance(result_a, list) else result_a.get("items", [])
    items_b = result_b if isinstance(result_b, list) else result_b.get("items", [])
    return {"items": items_a + items_b}


def extract_route_symbols(image_bytes: bytes) -> dict:
    """Pass 2: inline symbols from pipe route (split into fittings + flanges)."""
    prompt_fittings = _load_prompt("pass2a_fittings.txt")
    prompt_flanges = _load_prompt("pass2b_flanges.txt")
    result_a = _call_gemini(prompt_fittings, image_bytes)
    result_b = _call_gemini(prompt_flanges, image_bytes)
    return _merge_route_results(result_a, result_b)


def _call_openai(prompt_text: str, image_bytes: bytes) -> dict:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    client = OpenAI(api_key=api_key)
    base64_image = base64.b64encode(image_bytes).decode("utf-8")

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt_text},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                            },
                        },
                    ],
                }
            ],
            response_format={"type": "json_object"},
            max_tokens=8192,
            temperature=0.1,
        )
        raw_text = response.choices[0].message.content or ""
    except APITimeoutError as exc:
        raise TimeoutError("OpenAI API timed out.") from exc
    except Exception as exc:
        raise RuntimeError(f"OpenAI API request failed — {exc}") from exc

    return _parse_json_response(raw_text)


def extract_metadata_and_bom_openai(image_bytes: bytes) -> dict:
    """Pass 1: title block + BOM table (OpenAI fallback, split into metadata + BOM)."""
    prompt_meta = _load_prompt("pass1a_metadata.txt")
    prompt_bom = _load_prompt("pass1b_bom.txt")
    result_meta = _call_openai(prompt_meta, image_bytes)
    result_bom = _call_openai(prompt_bom, image_bytes)
    return _merge_metadata_and_bom(result_meta, result_bom)


def extract_route_symbols_openai(image_bytes: bytes) -> dict:
    """Pass 2: inline symbols from pipe route (OpenAI fallback, split into fittings + flanges)."""
    prompt_fittings = _load_prompt("pass2a_fittings.txt")
    prompt_flanges = _load_prompt("pass2b_flanges.txt")
    result_a = _call_openai(prompt_fittings, image_bytes)
    result_b = _call_openai(prompt_flanges, image_bytes)
    return _merge_route_results(result_a, result_b)
