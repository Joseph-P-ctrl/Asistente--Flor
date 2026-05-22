from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.database import get_db
from app.schemas.auth import LoginRequest, TokenResponse
from app.schemas.command import CommandRequest, CommandResult
from app.schemas.memory import MemoryCreate, MemoryRead
from app.services.auth_service import auth_service
from app.services.automation import automation_service
from app.services.memory_service import memory_service
from app.services.speech import speech_service

router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "flor-de-maria-ai-backend"}


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest) -> TokenResponse:
    token = auth_service.login(payload.username, payload.password)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return TokenResponse(access_token=token)


@router.post("/command/execute", response_model=CommandResult)
def execute_command(payload: CommandRequest, _user: dict = Depends(require_admin)) -> CommandResult:
    return automation_service.execute(payload.command)


@router.get("/voice/status")
def voice_status() -> dict:
    return speech_service.status()


@router.post("/voice/test")
def voice_test(text: str = "Prueba de audio. Si me escuchas, el sistema funciona correctamente.") -> dict:
    """Test TTS directly - verify audio output works."""
    speech_service.speak(text)
    return {
        "status": "spoke",
        "text": text,
        "last_error": speech_service._last_error,
    }


@router.get("/memory", response_model=list[MemoryRead])
def list_memory(db: Session = Depends(get_db), _user: dict = Depends(require_admin)) -> list[MemoryRead]:
    return memory_service.list(db)


@router.post("/memory", response_model=MemoryRead)
def create_memory(
    payload: MemoryCreate,
    db: Session = Depends(get_db),
    _user: dict = Depends(require_admin),
) -> MemoryRead:
    return memory_service.create(db, payload)
