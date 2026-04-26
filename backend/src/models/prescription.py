from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import uuid


class Medicine(BaseModel):
    name: str
    dosage: str = ""
    frequency: str = ""
    instructions: str = ""
    timing: str = ""  # morning, afternoon, evening, night


class PrescriptionData(BaseModel):
    prescription_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    patient_name: str = ""
    doctor_name: str = ""
    date: str = ""
    raw_text: str = ""
    medicines: list[Medicine] = []
    additional_instructions: str = ""
    image_url: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class VoiceQuery(BaseModel):
    text: str
    prescription_id: str


class VoiceResponse(BaseModel):
    answer: str
    medicines_referenced: list[str] = []
