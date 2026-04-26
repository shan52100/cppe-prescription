import os
import logging
import mlflow

logger = logging.getLogger("mlflow_tracker")

# SQLite db stored at backend/mlflow.db
_BASE = os.path.dirname(os.path.abspath(__file__))
_DB_PATH = os.path.normpath(os.path.join(_BASE, "..", "..", "mlflow.db"))
_DB_PATH_FWD = _DB_PATH.replace("\\", "/")
TRACKING_URI = os.getenv(
    "MLFLOW_TRACKING_URI",
    f"sqlite:///{_DB_PATH_FWD}",
)
mlflow.set_tracking_uri(TRACKING_URI)

EXPERIMENT_OCR = "MediVoice - OCR Benchmark"
EXPERIMENT_PARSING = "MediVoice - Parsing Evaluation"
EXPERIMENT_PIPELINE = "MediVoice - End2End Pipeline"


def _exp_id(name: str) -> str:
    exp = mlflow.get_experiment_by_name(name)
    if exp is None:
        return mlflow.create_experiment(name)
    return exp.experiment_id


def log_ocr_run(provider: str, model: str, latency_ms: float,
                chars_extracted: int, words_extracted: int,
                lines_extracted: int, success: bool = True) -> None:
    try:
        with mlflow.start_run(experiment_id=_exp_id(EXPERIMENT_OCR),
                              run_name=f"ocr_{provider}"):
            mlflow.log_params({"ocr_provider": provider, "ocr_model": model})
            mlflow.log_metrics({
                "ocr_latency_ms": round(latency_ms, 2),
                "chars_extracted": float(chars_extracted),
                "words_extracted": float(words_extracted),
                "lines_extracted": float(lines_extracted),
                "success": 1.0 if success else 0.0,
            })
    except Exception as e:
        logger.debug(f"MLflow OCR log skipped: {e}")


def log_parse_run(method: str, latency_ms: float, medicines_count: int,
                  patient_found: bool, doctor_found: bool,
                  fields_filled: int) -> None:
    try:
        with mlflow.start_run(experiment_id=_exp_id(EXPERIMENT_PARSING),
                              run_name=f"parse_{method}"):
            mlflow.log_param("parse_method", method)
            mlflow.log_metrics({
                "parse_latency_ms": round(latency_ms, 2),
                "medicines_extracted": float(medicines_count),
                "patient_found": 1.0 if patient_found else 0.0,
                "doctor_found": 1.0 if doctor_found else 0.0,
                "fields_filled": float(fields_filled),
            })
    except Exception as e:
        logger.debug(f"MLflow parse log skipped: {e}")


def log_pipeline_run(ocr_provider: str, parse_method: str,
                     ocr_ms: float, parse_ms: float,
                     storage_ms: float, total_ms: float,
                     medicines_count: int) -> None:
    try:
        with mlflow.start_run(experiment_id=_exp_id(EXPERIMENT_PIPELINE),
                              run_name=f"pipeline_{ocr_provider}"):
            mlflow.log_params({
                "ocr_provider": ocr_provider,
                "parse_method": parse_method,
            })
            mlflow.log_metrics({
                "ocr_latency_ms": round(ocr_ms, 2),
                "parse_latency_ms": round(parse_ms, 2),
                "storage_latency_ms": round(storage_ms, 2),
                "total_latency_ms": round(total_ms, 2),
                "medicines_extracted": float(medicines_count),
            })
    except Exception as e:
        logger.debug(f"MLflow pipeline log skipped: {e}")
