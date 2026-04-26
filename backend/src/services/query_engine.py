import logging
from src.models.prescription import PrescriptionData, VoiceResponse

logger = logging.getLogger("query_engine")

# Query intent patterns
INTENT_KEYWORDS = {
    "all_medicines": ["what medicines", "all medicines", "list medicines", "what drugs", "my medicines", "my prescription", "what should i take", "what do i take", "what are my"],
    "morning": ["morning", "breakfast", "wake up", "AM"],
    "afternoon": ["afternoon", "lunch", "midday", "noon"],
    "evening": ["evening", "dinner", "supper", "PM"],
    "night": ["night", "bedtime", "before sleep", "sleeping"],
    "dosage": ["dosage", "dose", "how much", "how many", "quantity", "strength"],
    "frequency": ["how often", "frequency", "times a day", "times daily", "when should"],
    "instructions": ["instructions", "how to take", "how should i", "before food", "after food", "with food", "empty stomach"],
    "specific_medicine": [],  # handled separately
}


def classify_intent(query: str) -> tuple[str, str]:
    """Classify the voice query intent. Returns (intent, medicine_name_if_any)."""
    query_lower = query.lower().strip()

    # Check for specific medicine name in query
    medicine_mentioned = ""

    # Check timing-based queries first
    for timing in ["morning", "afternoon", "evening", "night"]:
        if any(kw.lower() in query_lower for kw in INTENT_KEYWORDS[timing]):
            return f"timing_{timing}", medicine_mentioned

    # Check other intents
    for intent, keywords in INTENT_KEYWORDS.items():
        if intent.startswith("timing_"):
            continue
        if any(kw.lower() in query_lower for kw in keywords):
            return intent, medicine_mentioned

    # Default to listing all medicines
    return "all_medicines", medicine_mentioned


def find_medicine_in_query(query: str, prescription: PrescriptionData) -> str:
    """Check if the query mentions a specific medicine from the prescription."""
    query_lower = query.lower()
    for med in prescription.medicines:
        if med.name.lower() in query_lower:
            return med.name
    return ""


def answer_query(query: str, prescription: PrescriptionData) -> VoiceResponse:
    """Generate a spoken answer to a voice query about the prescription."""
    if not prescription.medicines:
        return VoiceResponse(
            answer="I couldn't find any medicines in this prescription. The text extracted was: " + (prescription.raw_text[:200] if prescription.raw_text else "empty"),
            medicines_referenced=[],
        )

    intent, _ = classify_intent(query)
    medicine_name = find_medicine_in_query(query, prescription)

    # If a specific medicine is mentioned, answer about that medicine
    if medicine_name:
        med = next((m for m in prescription.medicines if m.name.lower() == medicine_name.lower()), None)
        if med:
            parts = [f"{med.name}"]
            if med.dosage:
                parts.append(f"dosage is {med.dosage}")
            if med.frequency:
                parts.append(f"to be taken {med.frequency}")
            if med.timing:
                parts.append(f"in the {med.timing}")
            if med.instructions:
                parts.append(med.instructions)
            return VoiceResponse(
                answer=", ".join(parts) + ".",
                medicines_referenced=[med.name],
            )

    # Timing-based queries
    if intent.startswith("timing_"):
        timing = intent.replace("timing_", "")
        timing_meds = [m for m in prescription.medicines if timing in m.timing.lower()] if any(m.timing for m in prescription.medicines) else []

        if timing_meds:
            med_list = [f"{m.name} {m.dosage}".strip() for m in timing_meds]
            return VoiceResponse(
                answer=f"In the {timing}, you should take: {', and '.join(med_list)}.",
                medicines_referenced=[m.name for m in timing_meds],
            )
        else:
            # If no timing info, list all with a note
            med_list = [f"{m.name} {m.dosage}".strip() for m in prescription.medicines]
            return VoiceResponse(
                answer=f"The prescription doesn't specify {timing} timing specifically. Your medicines are: {', '.join(med_list)}. Please check with your doctor for exact timing.",
                medicines_referenced=[m.name for m in prescription.medicines],
            )

    # Dosage query
    if intent == "dosage":
        dosage_info = [f"{m.name}: {m.dosage}" for m in prescription.medicines if m.dosage]
        if dosage_info:
            return VoiceResponse(
                answer="Here are the dosages: " + ", ".join(dosage_info) + ".",
                medicines_referenced=[m.name for m in prescription.medicines if m.dosage],
            )

    # Frequency query
    if intent == "frequency":
        freq_info = [f"{m.name}: {m.frequency}" for m in prescription.medicines if m.frequency]
        if freq_info:
            return VoiceResponse(
                answer="Here's how often to take your medicines: " + ", ".join(freq_info) + ".",
                medicines_referenced=[m.name for m in prescription.medicines if m.frequency],
            )

    # Instructions query
    if intent == "instructions":
        instr_info = [f"{m.name}: {m.instructions}" for m in prescription.medicines if m.instructions]
        if instr_info:
            answer = "Instructions for your medicines: " + ", ".join(instr_info) + "."
        else:
            answer = "No specific food-related instructions found in the prescription."
        if prescription.additional_instructions:
            answer += f" Additional notes: {prescription.additional_instructions}"
        return VoiceResponse(
            answer=answer,
            medicines_referenced=[m.name for m in prescription.medicines],
        )

    # Default: list all medicines
    med_descriptions = []
    for m in prescription.medicines:
        desc = m.name
        if m.dosage:
            desc += f" {m.dosage}"
        if m.frequency:
            desc += f", {m.frequency}"
        if m.instructions:
            desc += f", {m.instructions}"
        med_descriptions.append(desc)

    answer = f"Your prescription has {len(prescription.medicines)} medicine{'s' if len(prescription.medicines) != 1 else ''}. "
    answer += ". ".join(med_descriptions) + "."

    if prescription.doctor_name:
        answer = f"Prescribed by {prescription.doctor_name}. " + answer

    return VoiceResponse(
        answer=answer,
        medicines_referenced=[m.name for m in prescription.medicines],
    )
