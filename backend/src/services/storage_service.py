import json
import os
import logging
from typing import Optional
from src.models.prescription import PrescriptionData
from src.config.aws import S3_BUCKET_NAME, OCR_MODE

logger = logging.getLogger("storage_service")

# Local storage fallback directory
LOCAL_STORAGE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "local_storage")
LOCAL_IMAGES_DIR = os.path.join(LOCAL_STORAGE_DIR, "images")
LOCAL_DATA_DIR = os.path.join(LOCAL_STORAGE_DIR, "data")


def _ensure_local_dirs():
    os.makedirs(LOCAL_IMAGES_DIR, exist_ok=True)
    os.makedirs(LOCAL_DATA_DIR, exist_ok=True)


def _use_aws() -> bool:
    """Check if AWS services should be used. Use AWS when S3 bucket is configured."""
    return bool(S3_BUCKET_NAME and S3_BUCKET_NAME != "prescription-images-bucket")


# ─── S3 / Local Image Storage ───

def upload_image(image_bytes: bytes, filename: str, prescription_id: str) -> str:
    """Upload prescription image. Returns the storage URL/path."""
    if _use_aws():
        return _upload_to_s3(image_bytes, filename, prescription_id)
    else:
        return _save_image_locally(image_bytes, filename, prescription_id)


def _upload_to_s3(image_bytes: bytes, filename: str, prescription_id: str) -> str:
    from src.config.aws import get_s3_client
    s3 = get_s3_client()
    key = f"prescriptions/{prescription_id}/{filename}"
    s3.put_object(
        Bucket=S3_BUCKET_NAME,
        Key=key,
        Body=image_bytes,
        ContentType="image/png",
        ServerSideEncryption="AES256",
    )
    url = f"https://{S3_BUCKET_NAME}.s3.amazonaws.com/{key}"
    logger.info(f"Uploaded to S3: {url}")
    return url


def _save_image_locally(image_bytes: bytes, filename: str, prescription_id: str) -> str:
    _ensure_local_dirs()
    dir_path = os.path.join(LOCAL_IMAGES_DIR, prescription_id)
    os.makedirs(dir_path, exist_ok=True)
    file_path = os.path.join(dir_path, filename)
    with open(file_path, "wb") as f:
        f.write(image_bytes)
    logger.info(f"Saved image locally: {file_path}")
    return file_path


# ─── DynamoDB / Local JSON Storage ───

def save_prescription(prescription: PrescriptionData) -> None:
    """Save prescription data to DynamoDB or local JSON."""
    if _use_aws():
        _save_to_dynamodb(prescription)
    else:
        _save_to_local(prescription)


def _save_to_dynamodb(prescription: PrescriptionData) -> None:
    from src.config.aws import get_dynamodb_table
    table = get_dynamodb_table()
    item = json.loads(prescription.model_dump_json())
    table.put_item(Item=item)
    logger.info(f"Saved to DynamoDB: {prescription.prescription_id}")


def _save_to_local(prescription: PrescriptionData) -> None:
    _ensure_local_dirs()
    file_path = os.path.join(LOCAL_DATA_DIR, f"{prescription.prescription_id}.json")
    with open(file_path, "w") as f:
        f.write(prescription.model_dump_json(indent=2))
    logger.info(f"Saved locally: {file_path}")


def get_prescription(prescription_id: str) -> Optional[PrescriptionData]:
    """Retrieve prescription data."""
    if _use_aws():
        return _get_from_dynamodb(prescription_id)
    else:
        return _get_from_local(prescription_id)


def _get_from_dynamodb(prescription_id: str) -> Optional[PrescriptionData]:
    from src.config.aws import get_dynamodb_table
    table = get_dynamodb_table()
    response = table.get_item(Key={"prescription_id": prescription_id})
    item = response.get("Item")
    if item:
        return PrescriptionData(**item)
    return None


def _get_from_local(prescription_id: str) -> Optional[PrescriptionData]:
    _ensure_local_dirs()
    file_path = os.path.join(LOCAL_DATA_DIR, f"{prescription_id}.json")
    if os.path.exists(file_path):
        with open(file_path, "r") as f:
            data = json.load(f)
        return PrescriptionData(**data)
    return None


def list_prescriptions() -> list[PrescriptionData]:
    """List all prescriptions."""
    if _use_aws():
        return _list_from_dynamodb()
    else:
        return _list_from_local()


def _list_from_dynamodb() -> list[PrescriptionData]:
    from src.config.aws import get_dynamodb_table
    table = get_dynamodb_table()
    response = table.scan()
    return [PrescriptionData(**item) for item in response.get("Items", [])]


def _list_from_local() -> list[PrescriptionData]:
    _ensure_local_dirs()
    prescriptions = []
    for filename in os.listdir(LOCAL_DATA_DIR):
        if filename.endswith(".json"):
            file_path = os.path.join(LOCAL_DATA_DIR, filename)
            with open(file_path, "r") as f:
                data = json.load(f)
            prescriptions.append(PrescriptionData(**data))
    prescriptions.sort(key=lambda p: p.created_at, reverse=True)
    return prescriptions
