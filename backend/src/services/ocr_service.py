import os
import time
import base64
import logging
from openai import OpenAI

from src.config.aws import OCR_MODE, get_textract_client
from src.services.mlflow_tracker import log_ocr_run

logger = logging.getLogger("ocr_service")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

OCR_PROMPT = """You are a medical prescription OCR system. Extract ALL text from this prescription image exactly as written.
Output the text line by line. Include:
- Doctor name and details
- Patient name
- Date
- All medicine names with dosage, frequency, and instructions
- Any additional notes

Output ONLY the extracted text, nothing else. No commentary."""


def extract_text_groq_vision(image_bytes: bytes) -> str:
    """Extract text from image using Groq Vision LLM."""
    client = OpenAI(
        api_key=GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1",
    )
    b64_image = base64.b64encode(image_bytes).decode("utf-8")

    if image_bytes[:4] == b'\x89PNG':
        media_type = "image/png"
    elif image_bytes[:2] == b'\xff\xd8':
        media_type = "image/jpeg"
    else:
        media_type = "image/png"

    t0 = time.time()
    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": OCR_PROMPT},
                    {"type": "image_url", "image_url": {"url": f"data:{media_type};base64,{b64_image}"}},
                ],
            }
        ],
        max_tokens=2000,
        temperature=0.1,
    )
    latency_ms = (time.time() - t0) * 1000
    text = response.choices[0].message.content.strip()

    log_ocr_run(
        provider="groq_vision",
        model="llama-4-scout-17b",
        latency_ms=latency_ms,
        chars_extracted=len(text),
        words_extracted=len(text.split()),
        lines_extracted=len([l for l in text.split("\n") if l.strip()]),
    )
    logger.info(f"Groq Vision extracted {len(text)} chars in {latency_ms:.0f}ms")
    return text


def extract_text_textract(image_bytes: bytes) -> str:
    """Extract text from image using AWS Textract."""
    client = get_textract_client()
    t0 = time.time()
    response = client.detect_document_text(Document={"Bytes": image_bytes})
    latency_ms = (time.time() - t0) * 1000

    lines = [b["Text"] for b in response.get("Blocks", []) if b["BlockType"] == "LINE"]
    text = "\n".join(lines).strip()

    log_ocr_run(
        provider="aws_textract",
        model="amazon-textract",
        latency_ms=latency_ms,
        chars_extracted=len(text),
        words_extracted=len(text.split()),
        lines_extracted=len(lines),
    )
    logger.info(f"Textract extracted {len(text)} chars in {latency_ms:.0f}ms")
    return text


def extract_text(image_bytes: bytes) -> str:
    """Extract text — Groq Vision (default) or AWS Textract."""
    if OCR_MODE == "textract":
        return extract_text_textract(image_bytes)
    return extract_text_groq_vision(image_bytes)
