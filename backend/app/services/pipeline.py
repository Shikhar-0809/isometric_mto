import logging
import os
import time

from app.models.mto import MTOResponse
from app.services.extractor import (
    extract_metadata_and_bom,
    extract_metadata_and_bom_openai,
    extract_route_symbols,
    extract_route_symbols_openai,
)
from app.services.postprocessor import merge_and_validate
from app.services.preprocessor import preprocess

logger = logging.getLogger(__name__)


def run_pipeline(file_bytes: bytes, content_type: str) -> MTOResponse:
    gemini_key = os.getenv("GEMINI_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")
    logger.info(f"DEBUG: GEMINI_API_KEY present: {bool(gemini_key)}")
    logger.info(f"DEBUG: OPENAI_API_KEY present: {bool(openai_key)}")
    logger.info(f"DEBUG: GEMINI_API_KEY length: {len(gemini_key) if gemini_key else 0}")

    start = time.time()
    image_bytes = preprocess(file_bytes, content_type)

    # Tier 1: Gemini
    if gemini_key:
        try:
            pass1 = extract_metadata_and_bom(image_bytes)
            pass2 = extract_route_symbols(image_bytes)
            result = merge_and_validate(pass1, pass2)
            result.provider = "gemini"
            result.processing_time_s = round(time.time() - start, 2)
            return result
        except Exception as e:
            logger.warning("Gemini failed: %s. Trying OpenAI...", e)

    # Tier 2: OpenAI
    if openai_key:
        try:
            pass1 = extract_metadata_and_bom_openai(image_bytes)
            pass2 = extract_route_symbols_openai(image_bytes)
            result = merge_and_validate(pass1, pass2)
            result.provider = "openai"
            result.processing_time_s = round(time.time() - start, 2)
            return result
        except Exception as e:
            logger.warning("OpenAI failed: %s. Falling back to mock...", e)

    # Tier 3: Mock
    from .mock_pipeline import get_mock_mto

    result = get_mock_mto()
    result.provider = "mock"
    result.processing_time_s = round(time.time() - start, 2)
    return result
