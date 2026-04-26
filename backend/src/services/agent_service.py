import os
import logging
from openai import OpenAI
from src.models.prescription import PrescriptionData

logger = logging.getLogger("agent_service")

CEREBRAS_API_KEY = os.getenv("CEREBRAS_API_KEY", "")

SYSTEM_PROMPT = """You are a friendly, helpful medical prescription voice assistant. You help patients understand their prescriptions.

You have access to the patient's prescription data below. Answer questions naturally and conversationally, as if speaking to the patient. Keep responses concise (2-3 sentences max) since they will be spoken aloud.

Guidelines:
- Be warm and reassuring
- Use simple language, avoid medical jargon unless the patient uses it
- Always mention medicine names, dosages, and timing clearly
- If asked about something not in the prescription, say so honestly
- Never give medical advice beyond what's in the prescription — suggest consulting the doctor for anything else

Prescription Data:
{prescription_context}"""


def _build_prescription_context(prescription: PrescriptionData) -> str:
    parts = []
    if prescription.patient_name:
        parts.append(f"Patient: {prescription.patient_name}")
    if prescription.doctor_name:
        parts.append(f"Doctor: {prescription.doctor_name}")
    if prescription.date:
        parts.append(f"Date: {prescription.date}")

    if prescription.medicines:
        parts.append("\nMedicines:")
        for i, med in enumerate(prescription.medicines, 1):
            line = f"  {i}. {med.name}"
            if med.dosage:
                line += f" — {med.dosage}"
            if med.frequency:
                line += f", {med.frequency}"
            if med.timing:
                line += f" ({med.timing})"
            if med.instructions:
                line += f" [{med.instructions}]"
            parts.append(line)

    if prescription.additional_instructions:
        parts.append(f"\nAdditional instructions: {prescription.additional_instructions}")

    parts.append(f"\nRaw OCR text:\n{prescription.raw_text}")
    return "\n".join(parts)


def chat_with_agent(
    user_message: str,
    prescription: PrescriptionData,
    chat_history: list[dict],
) -> str:
    """Chat with Cerebras-powered prescription agent."""
    client = OpenAI(
        api_key=CEREBRAS_API_KEY,
        base_url="https://api.cerebras.ai/v1",
    )

    context = _build_prescription_context(prescription)
    system_msg = SYSTEM_PROMPT.format(prescription_context=context)

    messages = [{"role": "system", "content": system_msg}]
    messages.extend(chat_history[-10:])  # keep last 10 turns
    messages.append({"role": "user", "content": user_message})

    response = client.chat.completions.create(
        model="llama3.1-8b",
        messages=messages,
        max_tokens=300,
        temperature=0.7,
    )

    answer = response.choices[0].message.content.strip()
    logger.info(f"Agent response ({len(answer)} chars): {answer[:80]}...")
    return answer
