from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.dependencies import get_store_dep, voice_principal
from app.schemas.voice import VoiceCallback
from app.services import voice_service
from app.utils.common import ok

router = APIRouter(tags=["voice"])


@router.post("/tasks/{task_id}/voice-callback")
def voice_callback(task_id: Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{3,40}$")], body: VoiceCallback,
                   actor=Depends(voice_principal), store=Depends(get_store_dep)):
    task, dup = voice_service.process_callback(store, task_id, body, actor)
    return ok({"task_id": task_id, "status": task["status"], "voice": task["voice"], "duplicate": dup},
              "Duplicate callback ignored." if dup else "Voice callback recorded.")
