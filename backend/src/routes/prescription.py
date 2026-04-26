import time
import logging
from fastapi import APIRouter, UploadFile, File, HTTPException

from src.services.ocr_service import extract_text
from src.services.prescription_parser import parse_prescription
from src.services.storage_service import upload_image, save_prescription, get_prescription, list_prescriptions
from src.services.mlflow_tracker import log_pipeline_run

logger = logging.getLogger("routes.prescription")
router = APIRouter(prefix="/api/prescriptions", tags=["prescriptions"])

ALLOWED_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp", "application/pdf"}


@router.post("/upload")
async def upload_prescription(file: UploadFile = File(...)):
    """Upload a prescription image, extract text via OCR, parse medicines."""
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}. Allowed: PNG, JPG, WebP, PDF")

    image_bytes = await file.read()
    if len(image_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum size is 10MB.")

    t_pipeline = time.time()

    # Step 1: OCR — latency tracked inside ocr_service + logged to MLflow
    t_ocr = time.time()
    try:
        raw_text = extract_text(image_bytes)
    except Exception as e:
        logger.error(f"OCR extraction failed: {e}")
        raise HTTPException(status_code=500, detail=f"OCR extraction failed: {str(e)}")
    ocr_ms = (time.time() - t_ocr) * 1000

    if not raw_text:
        raise HTTPException(status_code=422, detail="Could not extract any text from the image. Please upload a clearer image.")

    # Step 2: Parse — latency tracked inside prescription_parser + logged to MLflow
    t_parse = time.time()
    prescription = parse_prescription(raw_text)
    parse_ms = (time.time() - t_parse) * 1000

    # Step 3: Store image
    t_storage = time.time()
    try:
        image_url = upload_image(image_bytes, file.filename or "prescription.png", prescription.prescription_id)
        prescription.image_url = image_url
    except Exception as e:
        logger.warning(f"Image storage failed (continuing anyway): {e}")

    # Step 4: Save prescription data
    try:
        save_prescription(prescription)
    except Exception as e:
        logger.warning(f"Data storage failed (continuing anyway): {e}")
    storage_ms = (time.time() - t_storage) * 1000

    total_ms = (time.time() - t_pipeline) * 1000

    # Log full pipeline run to MLflow
    from src.config.aws import OCR_MODE
    ocr_provider = "aws_textract" if OCR_MODE == "textract" else "groq_vision"
    parse_method = "cerebras_llm" if prescription.medicines else "regex_fallback"
    log_pipeline_run(
        ocr_provider=ocr_provider,
        parse_method=parse_method,
        ocr_ms=ocr_ms,
        parse_ms=parse_ms,
        storage_ms=storage_ms,
        total_ms=total_ms,
        medicines_count=len(prescription.medicines),
    )

    return {
        "success": True,
        "prescription_id": prescription.prescription_id,
        "raw_text": raw_text,
        "prescription": prescription.model_dump(),
        "medicine_count": len(prescription.medicines),
    }


@router.get("/{prescription_id}")
async def get_prescription_by_id(prescription_id: str):
    """Get a prescription by ID."""
    prescription = get_prescription(prescription_id)
    if not prescription:
        raise HTTPException(status_code=404, detail="Prescription not found")
    return {"success": True, "prescription": prescription.model_dump()}


@router.get("/")
async def get_all_prescriptions():
    """List all prescriptions."""
    prescriptions = list_prescriptions()
    return {
        "success": True,
        "prescriptions": [p.model_dump() for p in prescriptions],
        "count": len(prescriptions),
    }
