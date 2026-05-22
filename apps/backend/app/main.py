from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router
from app.api.ws import ws_router
from app.core.config import settings
from app.core.database import Base, engine
from app.services.speech import speech_service

app = FastAPI(title="Flor de Maria AI Backend", version="0.1.0")

allowed_origins = [origin.strip() for origin in settings.allowed_origins.split(",") if origin.strip()]
if "*" in allowed_origins:
    allowed_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(ws_router)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    speech_service.start()


@app.on_event("shutdown")
def on_shutdown() -> None:
    speech_service.stop()
