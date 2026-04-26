"""
Prescription Voice Assistant - LiveKit Agent
Cerebras LLM + Deepgram STT + Silero VAD
Mode: Anam Avatar (video+TTS) or Cartesia TTS (audio-only) — selected by room metadata
"""

import asyncio
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / "backend" / ".env.local")
load_dotenv(Path(__file__).parent / ".env")

from livekit.agents import (  # noqa: E402
    Agent,
    AgentSession,
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
)
from livekit.plugins import anam, deepgram, cartesia, silero  # noqa: E402
from livekit.plugins import openai as lk_openai  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("prescription-agent")

for lib in ["websockets", "httpx", "httpcore"]:
    logging.getLogger(lib).setLevel(logging.WARNING)

BASE_INSTRUCTIONS = """You are a friendly, warm medical prescription voice assistant. Your name is Medi.

You help patients understand their prescriptions. You speak clearly and calmly, using simple language.

IMPORTANT BEHAVIOR:
- Keep responses SHORT (1-3 sentences max) since you are speaking aloud
- Be empathetic — many users are elderly or have difficulty reading prescriptions
- If the user asks about medicines, dosage, or timing, answer based on the prescription data below
- If you don't have prescription data yet, kindly ask them to upload one on the left panel
- Never give medical advice beyond what's written in the prescription
- Suggest consulting their doctor for anything outside the prescription
"""

GREETING = (
    "Hey there! I'm Medi, your prescription assistant. "
    "Upload your prescription image on the left side, "
    "and I'll help you understand your medicines, dosage, and timing. "
    "Ask me anything!"
)


def build_instructions(prescription_data: dict | None = None) -> str:
    """Build agent instructions, optionally including prescription context."""
    instructions = BASE_INSTRUCTIONS

    if prescription_data:
        instructions += "\n\n--- PRESCRIPTION DATA ---\n"
        if prescription_data.get("patient_name"):
            instructions += f"Patient: {prescription_data['patient_name']}\n"
        if prescription_data.get("doctor_name"):
            instructions += f"Doctor: {prescription_data['doctor_name']}\n"
        if prescription_data.get("date"):
            instructions += f"Date: {prescription_data['date']}\n"

        medicines = prescription_data.get("medicines", [])
        if medicines:
            instructions += f"\nMedicines ({len(medicines)}):\n"
            for i, med in enumerate(medicines, 1):
                line = f"  {i}. {med.get('name', 'Unknown')}"
                if med.get("dosage"):
                    line += f" — {med['dosage']}"
                if med.get("frequency"):
                    line += f", {med['frequency']}"
                if med.get("timing"):
                    line += f" ({med['timing']})"
                if med.get("instructions"):
                    line += f" [{med['instructions']}]"
                instructions += line + "\n"

        if prescription_data.get("additional_instructions"):
            instructions += f"\nAdditional instructions: {prescription_data['additional_instructions']}\n"

        if prescription_data.get("raw_text"):
            instructions += f"\nRaw prescription text:\n{prescription_data['raw_text']}\n"

        instructions += "\n--- END PRESCRIPTION DATA ---\n"
        instructions += "\nYou now have the patient's prescription. Help them understand their medicines, dosage, timing, and any special instructions. Be proactive — tell them what you see in the prescription."
    else:
        instructions += "\n\nNo prescription has been uploaded yet. Ask the user to upload a prescription image on the left panel."

    return instructions


async def entrypoint(ctx: JobContext):
    """Main agent entry point."""
    logger.info("Prescription agent starting...")

    await ctx.connect(auto_subscribe=AutoSubscribe.SUBSCRIBE_ALL)
    logger.info(f"Connected to room: {ctx.room.name}")

    cerebras_api_key = os.environ.get("CEREBRAS_API_KEY")
    deepgram_api_key = os.environ.get("DEEPGRAM_API_KEY")
    cartesia_api_key = os.environ.get("CARTESIA_API_KEY")
    anam_api_key = os.environ.get("ANAM_API_KEY")
    anam_voice_id = os.environ.get("ANAM_VOICE_ID")

    # Check room metadata for mode preference
    room_metadata = ctx.room.metadata or ""
    force_mode = ""
    try:
        meta = json.loads(room_metadata) if room_metadata else {}
        force_mode = meta.get("agent_mode", "")
    except json.JSONDecodeError:
        pass

    # VAD: Silero for voice activity detection
    vad_instance = silero.VAD.load(
        min_speech_duration=0.05,
        min_silence_duration=0.4,
        prefix_padding_duration=0.3,
        activation_threshold=0.45,
    )

    # STT: Deepgram Nova 3
    stt = deepgram.STT(
        api_key=deepgram_api_key,
        model="nova-3",
        language="en",
        smart_format=True,
    )

    # LLM: Cerebras (ultra-fast)
    llm = lk_openai.LLM.with_cerebras(
        model="llama3.1-8b",
        api_key=cerebras_api_key,
        temperature=0.7,
    )

    use_anam = False
    session = None
    agent = Agent(instructions=build_instructions())

    # --- Try Anam Avatar if requested or by default ---
    if force_mode != "cartesia" and anam_api_key and anam_voice_id:
        try:
            avatar = anam.AvatarSession(
                persona_config=anam.PersonaConfig(
                    name="Medi",
                    avatarId=anam_voice_id,
                ),
                api_key=anam_api_key,
                api_url="https://api.anam.ai",
            )
            session = AgentSession(
                stt=stt,
                llm=llm,
                vad=vad_instance,
                turn_detection="vad",
                allow_interruptions=True,
                min_endpointing_delay=0.3,
                max_endpointing_delay=2.0,
                preemptive_generation=True,
            )
            await avatar.start(session, room=ctx.room)
            use_anam = True
            logger.info("Anam avatar started — video + TTS active")
        except Exception as e:
            logger.warning(f"Anam failed ({e}), falling back to Cartesia")
            session = None
            use_anam = False

    if not use_anam:
        tts = cartesia.TTS(
            api_key=cartesia_api_key,
            model="sonic-2",
            voice="71a7ad14-091c-4e8e-a314-022ece01c121",
        )
        session = AgentSession(
            stt=stt,
            llm=llm,
            tts=tts,
            vad=vad_instance,
            turn_detection="vad",
            allow_interruptions=True,
            min_endpointing_delay=0.3,
            max_endpointing_delay=2.0,
            preemptive_generation=True,
        )
        logger.info("Using Cartesia TTS (audio-only)")

    # Start agent
    await session.start(agent=agent, room=ctx.room)

    mode = "Anam video avatar" if use_anam else "Cartesia audio-only"
    logger.info(f"Agent ready! Mode: {mode}")

    # --- Listen for prescription data from frontend ---
    @ctx.room.on("data_received")
    def on_data_received(data_packet):
        try:
            payload = data_packet.data.decode("utf-8") if isinstance(data_packet.data, bytes) else str(data_packet.data)
            message = json.loads(payload)

            if message.get("type") == "prescription_data":
                prescription = message.get("prescription", {})
                med_count = len(prescription.get("medicines", []))
                logger.info(f"Received prescription data: {med_count} medicines")

                # Update agent instructions with prescription context
                new_instructions = build_instructions(prescription)
                agent.update_instructions(new_instructions)
                logger.info("Agent instructions updated with prescription data")

                # Proactively tell the user about their prescription
                asyncio.ensure_future(_announce_prescription(session, prescription, use_anam))

        except Exception as e:
            logger.warning(f"Failed to process data message: {e}")

    # Greet the user
    await asyncio.sleep(2)
    try:
        if use_anam:
            await session.generate_reply(
                instructions="Greet the user warmly. Introduce yourself as Medi, their prescription assistant. Tell them to upload a prescription image on the left side and you'll help them understand their medicines. Keep it short and friendly (2-3 sentences)."
            )
        else:
            await session.say(GREETING, allow_interruptions=True)
    except Exception as e:
        logger.warning(f"Greeting failed: {e}")


async def _announce_prescription(session: AgentSession, prescription: dict, use_anam: bool):
    """Proactively announce the prescription details after upload."""
    await asyncio.sleep(1)
    try:
        meds = prescription.get("medicines", [])
        patient = prescription.get("patient_name", "")
        med_names = ", ".join(m.get("name", "") for m in meds[:5])

        prompt = f"The patient just uploaded their prescription. "
        if patient:
            prompt += f"The patient's name is {patient}. "
        if meds:
            prompt += f"It contains {len(meds)} medicine(s): {med_names}. "
        prompt += "Briefly acknowledge the upload and summarize what you see — mention the medicine names. Ask if they have any questions about their prescription. Keep it to 2-3 sentences."

        if use_anam:
            await session.generate_reply(instructions=prompt)
        else:
            await session.generate_reply(instructions=prompt)
    except Exception as e:
        logger.warning(f"Prescription announcement failed: {e}")


if __name__ == "__main__":
    logger.info("Starting prescription agent worker...")
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
