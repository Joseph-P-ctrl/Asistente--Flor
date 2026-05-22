import json
import os
import queue
import subprocess
import threading
import time
import unicodedata
from datetime import datetime
from pathlib import Path

from app.core.config import settings
from app.services.automation import automation_service
import asyncio
import sys
try:
    from app.api.ws import broadcast_event
except ImportError:
    broadcast_event = None

try:
    import pyttsx3
except Exception:  # pragma: no cover
    pyttsx3 = None

try:
    import sounddevice as sd
    from vosk import KaldiRecognizer, Model, SetLogLevel

    HAS_VOSK = True
except Exception:  # pragma: no cover
    HAS_VOSK = False
    sd = None
    KaldiRecognizer = None
    Model = None
    SetLogLevel = None


class SpeechService:
    # Commands that are dangerous and MUST require the wake word ("flor" / "asistente").
    # They are NEVER executed from the direct-keyword path or from ambient armed audio alone.
    _CRITICAL_KEYWORDS: frozenset[str] = frozenset([
        "bloquea", "bloqu", "lock",
        "apaga", "apagon", "shutdown",
        "reinicia", "reboot", "restart",
    ])
    # How long (seconds) to suppress any command after a critical one fires.
    _CRITICAL_SILENCE = 8.0
    # Dedup window (seconds) for critical commands — prevents re-fire after unlock.
    _CRITICAL_DEDUP = 60.0

    def __init__(self) -> None:
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._model = None
        self._engine = None
        self._tts_lock = threading.Lock()
        self._armed_until = 0.0
        self._ignore_until = 0.0
        self._last_error = ""
        self._device_label = ""
        self._last_heard = ""
        self._last_response = ""
        self._speaking = False                    # True while TTS is playing
        self._audio_queue: queue.Queue[bytes] | None = None  # shared with _run_loop
        self._last_cmd_text = ""                 # dedup: last executed command
        self._last_cmd_time = 0.0                # dedup: when it was executed
        self._last_critical_cmd = ""             # dedup: last critical command text
        self._last_critical_time = 0.0           # dedup: when last critical command fired

    def _resolved_model_path(self) -> str:
        configured = Path(settings.vosk_model_path)
        if configured.is_absolute():
            return str(configured)
        backend_root = Path(__file__).resolve().parents[2]
        return str((backend_root / configured).resolve())

    def status(self) -> dict[str, str | bool]:
        resolved_path = self._resolved_model_path()
        model_exists = os.path.isdir(resolved_path)
        return {
            "enabled": settings.voice_auto_listen,
            "running": self._thread is not None and self._thread.is_alive(),
            "has_vosk": HAS_VOSK,
            "model_exists": model_exists,
            "model_path": resolved_path,
            "last_error": self._last_error,
            "audio_device": self._device_label,
            "last_heard": self._last_heard,
            "last_response": self._last_response,
        }

    def _pick_input_device(self) -> tuple[int | None, int]:
        # Prefer default input device, fallback to first available mic.
        try:
            devices = sd.query_devices()
            default_input = sd.default.device[0] if sd.default.device else None
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(f"No se pudo consultar dispositivos de audio: {exc}") from exc

        selected_index = None
        if isinstance(default_input, int) and default_input >= 0:
            selected_index = default_input

        if selected_index is None:
            for idx, info in enumerate(devices):
                if info.get("max_input_channels", 0) > 0:
                    selected_index = idx
                    break

        if selected_index is None:
            raise RuntimeError("No se encontro microfono de entrada en el sistema")

        info = devices[selected_index]
        sample_rate = int(info.get("default_samplerate") or settings.voice_sample_rate)
        sample_rate = sample_rate if sample_rate > 0 else settings.voice_sample_rate
        self._device_label = str(info.get("name", f"device-{selected_index}"))
        return selected_index, sample_rate

    def start(self) -> None:
        self._last_error = ""
        if not settings.voice_auto_listen:
            self._last_error = "VOICE_AUTO_LISTEN=false"
            return
        if self._thread and self._thread.is_alive():
            return
        if not HAS_VOSK:
            self._last_error = "Dependencias de voz no instaladas (vosk/sounddevice)."
            return
        resolved_path = self._resolved_model_path()
        if not os.path.isdir(resolved_path):
            self._last_error = (
                f"Modelo Vosk no encontrado en {resolved_path}. "
                "Ejecuta scripts/setup-voice.ps1"
            )
            return

        try:
            SetLogLevel(-1)
            self._model = Model(resolved_path)
        except Exception as exc:  # pragma: no cover
            self._last_error = f"No se pudo cargar el modelo Vosk: {exc}"
            return

        if pyttsx3 is not None:
            try:
                self._engine = pyttsx3.init()
                # Configure TTS for better output
                self._engine.setProperty("rate", 150)  # Speed: slower for clarity
                self._engine.setProperty("volume", 1.0)  # Max volume
                
                # Try to find Spanish voice
                voices = self._engine.getProperty("voices")
                for voice in voices:
                    if "spanish" in voice.name.lower() or "es-es" in voice.id.lower():
                        self._engine.setProperty("voice", voice.id)
                        break
                
                # Test that engine works
                self._engine.say("Motor de voz inicializado.")
                self._engine.runAndWait()
            except Exception as exc:  # pragma: no cover
                self._last_error = f"Error init TTS: {exc}"
                self._engine = None

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        time.sleep(0.1)
        if not self._thread.is_alive() and not self._last_error:
            self._last_error = "El listener se detuvo al iniciar. Verifica dispositivo de microfono."
        self.speak(self._greeting())

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

    def speak(self, text: str) -> None:
        if not text:
            return
        # Estimate duration so ignore window covers the full playback.
        # ~12 chars/sec for Spanish TTS at rate=0, plus 2 s buffer.
        estimated = max(3.0, len(text) / 12 + 2.0)
        self._speaking = True
        self._ignore_until = time.time() + estimated
        if self._speak_with_windows_sapi(text):
            return
        if self._engine is None:
            self._last_error = "TTS engine not initialized"
            self._speaking = False
            return
        try:
            with self._tts_lock:
                self._engine.stop()
                self._engine.say(text)
                self._engine.runAndWait()
                self._last_error = ""
        except Exception as exc:  # pragma: no cover
            self._last_error = f"TTS speak failed: {str(exc)[:100]}"
        finally:
            # Reset after engine finishes
            self._ignore_until = time.time() + 2.0
            self._speaking = False
            self._drain_audio_queue()

    def _speak_with_windows_sapi(self, text: str) -> bool:
        if os.name != "nt":
            return False
        try:
            escaped = text.replace("`", "``").replace('"', "`\"")
            ps_cmd = (
                "Add-Type -AssemblyName System.Speech; "
                "$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$synth.Volume = 100; "
                "$synth.Rate = 0; "
                f'$synth.Speak("{escaped}")'
            )
            subprocess.run(
                ["powershell", "-NoLogo", "-NoProfile", "-STA", "-Command", ps_cmd],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=60,
            )
            # Speech finished — reset ignore window and drop buffered mic audio
            self._last_error = ""
            self._ignore_until = time.time() + 2.0
            self._speaking = False
            self._drain_audio_queue()
            return True
        except Exception:  # pragma: no cover
            self._speaking = False
            return False

    def _greeting(self) -> str:
        hour = datetime.now().hour
        if hour < 12:
            return "Hola, muy buenos dias ingeniero Joseph. Estoy lista para tus comandos."
        if hour < 19:
            return "Hola, muy buenas tardes ingeniero Joseph. Estoy lista para tus comandos."
        return "Hola, muy buenas noches ingeniero Joseph. Estoy lista para tus comandos."

    def _normalize(self, text: str) -> str:
        text = unicodedata.normalize("NFD", text)
        text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
        text = "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in text)
        return " ".join(text.lower().strip().split())

    def _presence_reply(self) -> str:
        replies = [
            "Si, aqui estoy. Escuchando tus comandos.",
            "Presente. Que necesitas?",
            "Aqui estoy. Dime que hacer.",
            "Si, te escucho claro. Adelante.",
        ]
        import random
        return random.choice(replies)

    def _is_presence_question(self, text: str) -> bool:
        keywords = [
            "estas", "ahi", "escuchas", "puedes", "sigues",
            "presente", "vivo", "activo", "funcionas", "andas",
            "oyeme", "oyes", "entiende",
        ]
        # Be very permissive: if ANY presence keyword is found, treat as presence check
        return any(kw in text for kw in keywords)

    def _drain_audio_queue(self) -> None:
        """Discard buffered mic audio captured while the assistant was speaking."""
        if self._audio_queue is None:
            return
        drained = 0
        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
                drained += 1
            except queue.Empty:
                break

    def _run_loop(self) -> None:
        self._last_error = ""
        self._audio_queue = queue.Queue()

        def callback(indata, _frames, _time_info, _status):
            # Drop audio while TTS is playing to prevent self-echo commands
            if self._stop_event.is_set() or self._speaking:
                return
            self._audio_queue.put(bytes(indata))  # type: ignore[union-attr]

            # Emitir evento de "escuchando" (audio detectado)
            if broadcast_event:
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        loop.create_task(broadcast_event({"type": "listening"}))
                except Exception:
                    pass

        try:
            device_idx, sample_rate = self._pick_input_device()
            recognizer = KaldiRecognizer(self._model, sample_rate)
            with sd.RawInputStream(
                samplerate=sample_rate,
                blocksize=8000,
                dtype="int16",
                channels=1,
                device=device_idx,
                callback=callback,
            ):
                while not self._stop_event.is_set():
                    try:
                        data = self._audio_queue.get(timeout=0.5)  # type: ignore[union-attr]
                    except queue.Empty:
                        continue
                    if recognizer.AcceptWaveform(data):
                        payload = json.loads(recognizer.Result())
                        text = payload.get("text", "").strip()
                        if text:
                            # Emitir evento de "procesando" (voz reconocida)
                            if broadcast_event:
                                try:
                                    loop = asyncio.get_event_loop()
                                    if loop.is_running():
                                        loop.create_task(broadcast_event({"type": "processing", "text": text}))
                                except Exception:
                                    pass
                            self._handle_text(text)
        except Exception as exc:  # pragma: no cover
            self._last_error = f"Error en escucha de voz: {exc}"

    def _handle_text(self, text: str) -> None:  # noqa: C901
        now = time.time()
        if now < self._ignore_until:
            return

        normalized = self._normalize(text)
        # Ignore very short blips (1-2 words) that are not commands or names
        if not normalized or len(normalized) < 3:
            return

        self._last_heard = normalized

        has_flor = "flor" in normalized
        has_asistente = "asistente" in normalized
        called_by_name = has_flor or has_asistente

        if called_by_name:
            # Strip wake word(s) to extract the real command
            command = normalized
            for wake in ["flor de maria", "flor", "asistente"]:
                command = command.replace(wake, "", 1).strip()

            # Just called by name or asked if present → acknowledge and arm
            if not command or self._is_presence_question(normalized):
                response = self._presence_reply()
                self._last_response = response
                self.speak(response)
                # Keep armed for 20 s so next utterance is a command
                self._armed_until = now + 20
                return

            # Name + command in one sentence → execute (critical allowed because wake word present)
            self._armed_until = now + 20
            self._execute(command, critical_allowed=True)
            return

        # Armed window: every utterance is treated as a command.
        # Critical commands still require wake word even when armed —
        # ambient noise / TV audio must never trigger lock/shutdown.
        if now <= self._armed_until:
            if self._is_critical(normalized):
                # Require wake word — do not re-arm, do not execute.
                return
            # Refresh window so chained non-critical commands keep working
            self._armed_until = now + 20
            self._execute(normalized, critical_allowed=False)
            return

        # Outside armed window: free mode always on for non-critical commands.
        # We still protect critical commands, which require wake word.
        self._execute(normalized, critical_allowed=False)
        return

        # Ignore noise / ambient speech silently

    def _is_critical(self, normalized: str) -> bool:
        """Return True if any critical keyword appears in normalized text."""
        return any(kw in normalized for kw in self._CRITICAL_KEYWORDS)

    def _is_direct_command(self, normalized: str) -> bool:
        """Commands that fire WITHOUT the wake word, from ambient speech.
        Critical (dangerous) commands are intentionally excluded — they require
        the wake word so they can never be triggered by ambient noise."""
        direct_keywords = [
            # Folders
            "crea", "crear", "carpeta", "folder", "directorio", "haz", "genera",
            # Apps
            "abre", "pon", "ejecuta",
            # Browser & Search
            "navegador", "browser", "chrome", "edge", "firefox", "busca", "buscar", "googleá", "google",
            # Music & YouTube
            "musica", "cancion", "spotify", "youtube", "toca", "play",
            # Click / type
            "escribe", "dicta", "click", "clic",
            # NOTE: lock / shutdown / restart are intentionally NOT here.
            # They require "flor" or "asistente" as wake word.
        ]
        return any(kw in normalized for kw in direct_keywords)

    def _execute(self, command: str, *, critical_allowed: bool = False) -> None:
        """Execute a command.  Critical commands only run when critical_allowed=True
        (i.e. the wake word was explicitly spoken in the same utterance)."""
        now = time.time()
        norm = self._normalize(command)

        # Block critical commands unless wake word was present in this utterance.
        if self._is_critical(norm):
            if not critical_allowed:
                # Silently ignore — do NOT speak, do NOT arm, do NOT log.
                return
            # Extended dedup for critical commands: 60 seconds.
            if norm == self._last_critical_cmd and now - self._last_critical_time < self._CRITICAL_DEDUP:
                return
        else:
            # Standard dedup: skip if exact same command fired within 5 seconds.
            if norm == self._last_cmd_text and now - self._last_cmd_time < 5.0:
                return

        result = automation_service.execute(command)
        # detail="" means no pattern matched — stay silent
        if not result.detail:
            return

        self._last_cmd_text = norm
        self._last_cmd_time = now
        self._last_response = result.detail

        # Emitir evento de "ejecutando" (acción tomada)
        if broadcast_event:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    loop.create_task(broadcast_event({"type": "executed", "command": command, "response": result.detail}))
            except Exception:
                pass

        # After a critical command: fully disarm so armed-window cannot re-trigger.
        if self._is_critical(norm):
            self._last_critical_cmd = norm
            self._last_critical_time = now
            self._armed_until = 0.0           # Disarm completely
            try:
                self.speak(result.detail)
            except Exception as exc:  # pragma: no cover
                self._last_error = f"Error en TTS: {exc}"
            # Extra long silence window + drain after critical command
            self._ignore_until = time.time() + self._CRITICAL_SILENCE
            self._drain_audio_queue()
            return

        try:
            self.speak(result.detail)
        except Exception as exc:  # pragma: no cover
            self._last_error = f"Error en TTS: {exc}"


speech_service = SpeechService()
