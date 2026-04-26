import os
import json
import time
import logging
from openai import OpenAI
from src.models.prescription import Medicine, PrescriptionData
from src.services.mlflow_tracker import log_parse_run

logger = logging.getLogger("prescription_parser")

CEREBRAS_API_KEY = os.getenv("CEREBRAS_API_KEY", "")

PARSE_PROMPT = """You are a medical prescription parser. Given raw OCR text from a prescription image, extract structured data.

Return ONLY valid JSON with this exact structure (no markdown, no explanation):
{
  "patient_name": "string or empty",
  "doctor_name": "string or empty",
  "date": "string or empty",
  "medicines": [
    {
      "name": "medicine name",
      "dosage": "dosage if found (e.g. 500mg, 10ml)",
      "frequency": "how often (e.g. twice daily, every 8 hours)",
      "timing": "when to take (e.g. morning, after meals)",
      "instructions": "any special instructions"
    }
  ],
  "additional_instructions": "any extra notes from the prescription"
}

Rules:
- Extract ALL medicines/drugs/treatments mentioned, even if dosage is missing
- Include items like "Bronchodilator", "Bicarb", "Saline", "Inhaler" etc. as medicines
- If a line is numbered (1., 2., etc.) under "Prescriptions:" or "Rx:", treat each as a medicine
- For patient name, look for "Patient's Name:", "Patient:", "Name:" etc.
- For doctor name, look for "Dr.", "Doctor", "Physician", "Prescriber" etc.
- If info is missing, use empty string — never make up data
- Return valid JSON only, no extra text"""


def parse_prescription(raw_text: str) -> PrescriptionData:
    """Parse raw OCR text into structured prescription data using Cerebras LLM."""
    if not raw_text.strip():
        return PrescriptionData(raw_text=raw_text)

    if CEREBRAS_API_KEY:
        try:
            return _parse_with_llm(raw_text)
        except Exception as e:
            logger.warning(f"LLM parsing failed, falling back to basic: {e}")

    return _parse_basic(raw_text)


def _parse_with_llm(raw_text: str) -> PrescriptionData:
    """Use Cerebras LLM to parse prescription text into structured data."""
    client = OpenAI(
        api_key=CEREBRAS_API_KEY,
        base_url="https://api.cerebras.ai/v1",
    )

    t0 = time.time()
    response = client.chat.completions.create(
        model="llama3.1-8b",
        messages=[
            {"role": "system", "content": PARSE_PROMPT},
            {"role": "user", "content": f"Parse this prescription:\n\n{raw_text}"},
        ],
        max_tokens=1500,
        temperature=0.1,
    )
    latency_ms = (time.time() - t0) * 1000

    result_text = response.choices[0].message.content.strip()

    if result_text.startswith("```"):
        result_text = result_text.split("\n", 1)[-1]
        if result_text.endswith("```"):
            result_text = result_text[:-3]
        result_text = result_text.strip()

    parsed = json.loads(result_text)
    medicines = []
    for med in parsed.get("medicines", []):
        medicines.append(Medicine(
            name=med.get("name", "Unknown"),
            dosage=med.get("dosage", ""),
            frequency=med.get("frequency", ""),
            timing=med.get("timing", ""),
            instructions=med.get("instructions", ""),
        ))

    prescription = PrescriptionData(
        patient_name=parsed.get("patient_name", ""),
        doctor_name=parsed.get("doctor_name", ""),
        date=parsed.get("date", ""),
        raw_text=raw_text,
        medicines=medicines,
        additional_instructions=parsed.get("additional_instructions", ""),
    )

    fields_filled = sum(
        bool(m.name) + bool(m.dosage) + bool(m.frequency) +
        bool(m.timing) + bool(m.instructions)
        for m in medicines
    )
    log_parse_run(
        method="cerebras_llm",
        latency_ms=latency_ms,
        medicines_count=len(medicines),
        patient_found=bool(prescription.patient_name),
        doctor_found=bool(prescription.doctor_name),
        fields_filled=fields_filled,
    )
    logger.info(f"LLM parsed {len(medicines)} medicines in {latency_ms:.0f}ms")
    return prescription


def _parse_basic(raw_text: str) -> PrescriptionData:
    """Basic fallback parser — extracts what it can without LLM."""
    t0 = time.time()
    lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
    patient_name = ""
    doctor_name = ""

    for line in lines:
        lower = line.lower()
        if "patient" in lower and "name" in lower:
            parts = line.split(":", 1)
            if len(parts) > 1 and parts[1].strip():
                patient_name = parts[1].strip()
        if lower.startswith("dr.") or lower.startswith("dr ") or "doctor" in lower:
            if not doctor_name:
                doctor_name = line.strip()

    latency_ms = (time.time() - t0) * 1000
    log_parse_run(
        method="regex_fallback",
        latency_ms=latency_ms,
        medicines_count=0,
        patient_found=bool(patient_name),
        doctor_found=bool(doctor_name),
        fields_filled=int(bool(patient_name)) + int(bool(doctor_name)),
    )
    return PrescriptionData(patient_name=patient_name, doctor_name=doctor_name, raw_text=raw_text)
