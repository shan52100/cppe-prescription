import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.routes.prescription import router as prescription_router
from src.routes.voice import router as voice_router
from src.routes.livekit import router as livekit_router

# Load environment
load_dotenv(".env.local")
load_dotenv(".env")

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=" * 60)
    logger.info("  Prescription Voice Assistant — Starting Up")
    logger.info(f"  OCR Mode: {os.getenv('OCR_MODE', 'groq')}")
    s3 = os.getenv("S3_BUCKET_NAME", "")
    logger.info(f"  Storage: {'AWS S3 + DynamoDB' if s3 and s3 != 'prescription-images-bucket' else 'Local filesystem'}")
    logger.info("=" * 60)
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="Prescription Voice Assistant API",
    description="Upload medical prescriptions, extract medicine data via OCR, and query via voice",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(prescription_router)
app.include_router(voice_router)
app.include_router(livekit_router)


@app.get("/api/health")
async def health_check():
    s3_bucket = os.getenv("S3_BUCKET_NAME", "")
    uses_aws = bool(s3_bucket and s3_bucket != "prescription-images-bucket")
    return {
        "status": "healthy",
        "service": "Prescription Voice Assistant",
        "ocr_mode": os.getenv("OCR_MODE", "groq"),
        "storage": "aws" if uses_aws else "local",
    }


# Serve uploaded images in local mode
local_images_dir = os.path.join(os.path.dirname(__file__), "..", "local_storage", "images")
if os.path.isdir(local_images_dir):
    app.mount("/images", StaticFiles(directory=local_images_dir), name="images")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("src.main:app", host="0.0.0.0", port=port, reload=True)
