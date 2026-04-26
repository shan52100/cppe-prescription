import os
import json
import logging
import time
import hashlib

from fastapi import APIRouter
from pydantic import BaseModel
from livekit.api import AccessToken, VideoGrants, LiveKitAPI
from livekit.api.room_service import CreateRoomRequest

logger = logging.getLogger("routes.livekit")
router = APIRouter(prefix="/api/livekit", tags=["livekit"])


class ConnectionRequest(BaseModel):
    agent_mode: str = "cartesia"  # "anam" or "cartesia"


@router.post("/connection-details")
async def get_connection_details(req: ConnectionRequest = ConnectionRequest()):
    """Generate LiveKit connection details for the frontend."""
    livekit_url = os.getenv("LIVEKIT_URL", "")
    api_key     = os.getenv("LIVEKIT_API_KEY", "")
    api_secret  = os.getenv("LIVEKIT_API_SECRET", "")

    if not all([livekit_url, api_key, api_secret]):
        return {"error": "LiveKit not configured"}

    room_name            = f"prescription-room-{hashlib.md5(str(time.time()).encode()).hexdigest()[:8]}"
    participant_identity = f"user-{hashlib.md5(str(time.time() + 1).encode()).hexdigest()[:6]}"
    room_metadata        = json.dumps({"agent_mode": req.agent_mode})

    # Create the room with metadata so the agent can read it
    try:
        async with LiveKitAPI(url=livekit_url, api_key=api_key, api_secret=api_secret) as lk:
            await lk.room.create_room(CreateRoomRequest(
                name=room_name,
                metadata=room_metadata,
            ))
        logger.info(f"Room {room_name} created with metadata")
    except Exception as e:
        logger.warning(f"Room pre-create failed (room will be auto-created): {e}")

    # Generate participant JWT
    token = (
        AccessToken(api_key, api_secret)
        .with_identity(participant_identity)
        .with_name("Patient")
        .with_grants(VideoGrants(
            room_join=True,
            room=room_name,
            can_publish=True,
            can_publish_data=True,
            can_subscribe=True,
        ))
    )

    jwt_token = token.to_jwt()
    logger.info(f"LiveKit token for room={room_name}, mode={req.agent_mode}")

    return {
        "serverUrl":        livekit_url,
        "roomName":         room_name,
        "participantToken": jwt_token,
        "participantName":  "Patient",
    }
