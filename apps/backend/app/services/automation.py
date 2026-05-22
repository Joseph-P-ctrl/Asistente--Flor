import os
import re
import subprocess
import webbrowser
from pathlib import Path

from app.schemas.command import CommandResult

try:
    import pyautogui as _pyautogui
    import pyperclip as _pyperclip
    _pyautogui.FAILSAFE = False
    _pyautogui.PAUSE = 0.05
    _HAS_PYAUTOGUI = True
except Exception:  # pragma: no cover
    _pyautogui = None  # type: ignore[assignment]
    _pyperclip = None  # type: ignore[assignment]
    _HAS_PYAUTOGUI = False

# Articles/possessives that Vosk includes and break pattern matching
_ARTICLES = re.compile(
    r'\b(el|la|los|las|un|una|unos|unas|al|del|mi|tu|su|le|lo|me|te)\b'
)

# Known Windows app aliases → executable or URI
_APP_MAP: list[tuple[list[str], str]] = [
    (["calculadora", "calculator"], "calc.exe"),
    (["bloc de notas", "notepad", "notas"], "notepad.exe"),
    (["paint", "pintura"], "mspaint.exe"),
    (["word", "microsoft word"], "word_new"),
    (["excel"], "excel.exe"),
    (["powerpoint", "presentacion"], "powerpnt.exe"),
    (["explorador de archivos", "explorador", "mis documentos"], "explorer.exe"),
    (["administrador de tareas", "task manager", "tareas"], "taskmgr.exe"),
    (["configuracion", "ajustes", "configuraciones"], "ms-settings:"),
    (["camara"], "microsoft.windows.camera:"),
    (["discord"], "discord"),
    (["telegram"], "telegram"),
    (["whatsapp"], "whatsapp"),
    (["vlc"], "vlc"),
    (["spotify"], "spotify"),
]

_BROWSER_WORDS = {"navegador", "browser", "chrome", "edge", "firefox", "internet", "opera"}


class AutomationService:
    def __init__(self) -> None:
        self.desktop_dir = Path.home() / "Desktop"

    def _clean(self, text: str) -> str:
        """Strip Spanish articles/possessives and collapse spaces."""
        return " ".join(_ARTICLES.sub(" ", text).split())

    def _match_known_app(self, text: str) -> CommandResult | None:
        """Return a result if text contains a known app keyword, else None."""
        for aliases, exe in _APP_MAP:
            if any(alias in text for alias in aliases):
                if exe == "word_new":
                    # /n opens Word directly with a new blank document
                    subprocess.Popen(["cmd", "/c", "start", "", "winword", "/n"], shell=False)
                    return CommandResult(
                        accepted=True,
                        detail="Abriendo Word con documento en blanco. Di 'escribe' seguido de tu texto para escribir.",
                    )
                if exe.endswith(":"):
                    subprocess.Popen(["cmd", "/c", "start", "", exe], shell=False)
                else:
                    subprocess.Popen(["cmd", "/c", "start", "", exe], shell=False)
                label = aliases[0].capitalize()
                return CommandResult(accepted=True, detail=f"Abriendo {label}")
        return None

    def _click_named_target(self, target: str) -> CommandResult:
        """Simula un clic en un elemento de UI conocido o en coordenadas."""
        if not _HAS_PYAUTOGUI:
            return CommandResult(accepted=False, detail="Módulo de automatización no disponible.")
        import time as _t
        _t.sleep(0.3)
        # Elemento: documento en blanco (Word start screen)
        if any(t in target for t in ["documento en blanco", "documento blanco", "en blanco", "nueva pagina", "pagina nueva"]):
            _pyautogui.hotkey("ctrl", "n")
            return CommandResult(accepted=True, detail="Abriendo documento en blanco")
        # Elemento: aceptar / ok / boton aceptar
        if any(t in target for t in ["aceptar", "ok", "confirmar", "si"]):
            _pyautogui.press("enter")
            return CommandResult(accepted=True, detail="Click en Aceptar")
        # Elemento: cancelar / cerrar
        if any(t in target for t in ["cancelar", "cerrar", "no"]):
            _pyautogui.press("escape")
            return CommandResult(accepted=True, detail="Click en Cancelar")
        # Coordenadas numéricas: "click en 500 300"
        coord_m = re.search(r'(\d+)\D+(\d+)', target)
        if coord_m:
            x, y = int(coord_m.group(1)), int(coord_m.group(2))
            _pyautogui.click(x, y)
            return CommandResult(accepted=True, detail=f"Click en ({x}, {y})")
        return CommandResult(accepted=False, detail=f"No reconozco el elemento '{target}' para hacer click")

    def _type_text(self, text: str) -> CommandResult:
        """Paste text into the currently focused window via clipboard."""
        if not _HAS_PYAUTOGUI or _pyperclip is None:
            return CommandResult(
                accepted=False,
                detail="Para escribir por voz reinicia la asistente (ya instale las dependencias).",
            )
        try:
            import time as _t
            _pyperclip.copy(text)
            _t.sleep(0.25)
            _pyautogui.hotkey("ctrl", "v")
            return CommandResult(accepted=True, detail=f"Escribiendo: {text[:80]}")
        except Exception as exc:  # pragma: no cover
            return CommandResult(accepted=False, detail=f"Error al escribir: {exc}")

    def _hotkey(self, *keys: str) -> CommandResult:
        if not _HAS_PYAUTOGUI:
            return CommandResult(accepted=False, detail="Modulo de teclado no disponible.")
        try:
            _pyautogui.hotkey(*keys)
            return CommandResult(accepted=True, detail=f"Atajo {'+'.join(keys).upper()} ejecutado")
        except Exception as exc:  # pragma: no cover
            return CommandResult(accepted=False, detail=f"Error en atajo: {exc}")

    def _press_key_by_name(self, key_phrase: str) -> CommandResult:
        _KEY_MAP = [
            (["enter", "intro", "aceptar", "confirmar", "ok"], "enter"),
            (["retroceso", "borrar", "backspace"], "backspace"),
            (["espacio"], "space"),
            (["escape", "esc", "cancelar", "salir"], "escape"),
            (["tab", "tabulacion", "siguiente campo"], "tab"),
            (["arriba", "sube"], "up"),
            (["abajo", "baja"], "down"),
            (["izquierda"], "left"),
            (["derecha"], "right"),
            (["inicio"], "home"),
            (["fin"], "end"),
            (["pagina arriba"], "pageup"),
            (["pagina abajo"], "pagedown"),
            (["suprimir", "eliminar", "delete"], "delete"),
        ]
        if not _HAS_PYAUTOGUI:
            return CommandResult(accepted=False, detail="Modulo de teclado no disponible.")
        for names, key in _KEY_MAP:
            if any(name in key_phrase for name in names):
                try:
                    _pyautogui.press(key)
                    return CommandResult(accepted=True, detail=f"Tecla '{names[0]}' presionada")
                except Exception as exc:  # pragma: no cover
                    return CommandResult(accepted=False, detail=f"Error: {exc}")
        return CommandResult(accepted=False, detail=f"Tecla no reconocida: '{key_phrase}'")

    def _safe_folder_name(self, raw_name: str) -> str:
        safe = re.sub(r"[^a-zA-Z0-9 _-]", "", raw_name).strip()
        return safe[:64] or "Nueva Carpeta"

    def _create_folder(self, folder_name: str) -> CommandResult:
        folder = self.desktop_dir / self._safe_folder_name(folder_name)
        folder.mkdir(parents=True, exist_ok=True)
        return CommandResult(accepted=True, detail=f"Carpeta creada en: {folder}")

    def _open_browser(self, search_term: str | None = None) -> CommandResult:
        if search_term and search_term.strip():
            query = search_term.replace(" ", "+").strip()
            webbrowser.open(f"https://www.google.com/search?q={query}")
            return CommandResult(accepted=True, detail=f"Buscando '{search_term}' en Google")
        webbrowser.open("https://www.google.com")
        return CommandResult(accepted=True, detail="Abriendo navegador")

    def _open_vscode(self) -> CommandResult:
        if os.name == "nt":
            subprocess.Popen(["cmd", "/c", "start", "", "code"], shell=False)
            return CommandResult(accepted=True, detail="Abriendo Visual Studio Code")
        return CommandResult(accepted=False, detail="Solo disponible en Windows")

    def _lock_machine(self) -> CommandResult:
        if os.name != "nt":
            return CommandResult(accepted=False, detail="Solo disponible en Windows")
        subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"], shell=False)
        return CommandResult(accepted=True, detail="Bloqueando el equipo")

    def _shutdown_machine(self) -> CommandResult:
        if os.name != "nt":
            return CommandResult(accepted=False, detail="Solo disponible en Windows")
        subprocess.Popen(["shutdown", "/s", "/t", "10"], shell=False)
        return CommandResult(accepted=True, detail="Apagando el equipo en 10 segundos")

    def _restart_machine(self) -> CommandResult:
        if os.name != "nt":
            return CommandResult(accepted=False, detail="Solo disponible en Windows")
        subprocess.Popen(["shutdown", "/r", "/t", "10"], shell=False)
        return CommandResult(accepted=True, detail="Reiniciando el equipo en 10 segundos")

    def _cancel_shutdown(self) -> CommandResult:
        if os.name != "nt":
            return CommandResult(accepted=False, detail="Solo disponible en Windows")
        subprocess.Popen(["shutdown", "/a"], shell=False)
        return CommandResult(accepted=True, detail="Apagado o reinicio cancelado")

    def _open_app(self, app_name: str) -> CommandResult:
        if os.name != "nt":
            return CommandResult(accepted=False, detail="Solo disponible en Windows")
        cleaned = app_name.strip().strip('"')
        if not cleaned:
            return CommandResult(accepted=False, detail="No indicaste que aplicacion abrir")
        subprocess.Popen(["cmd", "/c", "start", "", cleaned], shell=False)
        return CommandResult(accepted=True, detail=f"Abriendo {cleaned}")

    def _unlock_machine(self) -> CommandResult:
        return CommandResult(
            accepted=False,
            detail="Windows no permite desbloqueo por voz. Usa tu PIN o Windows Hello.",
        )

    def execute(self, command: str) -> CommandResult:  # noqa: C901
        raw = command.lower().strip()
        # Remove articles so "abre el navegador" == "abre navegador"
        n = self._clean(raw)

        # ── 0. ESCRITURA, CLIC Y TECLADO (máxima prioridad) ─────────────────
        write_m = re.search(r'^(?:escribe|dicta|anota|tipea)\s+(.+)$', n)
        if write_m:
            return self._type_text(write_m.group(1).strip())

        click_m = re.search(
            r'^(?:haz|da|hacer|dar|dale|haz me|hazme)\s+(?:un\s+)?click\s+en\s+(.+)$', n
        ) or re.search(r'^(?:click|clic)\s+en\s+(.+)$', n)
        if click_m:
            return self._click_named_target(click_m.group(1).strip())

        press_m = re.search(r'^(?:presiona|oprime|pulsa|aprieta)\s+(.+)$', n)
        if press_m:
            return self._press_key_by_name(press_m.group(1).strip())

        if any(x in n for x in ["guarda", "guardar archivo", "guardar documento", "ctrl s"]):
            return self._hotkey("ctrl", "s")
        if any(x in n for x in ["nuevo documento", "documento nuevo", "documento blanco", "documento vacio"]):
            return self._hotkey("ctrl", "n")
        if any(x in n for x in ["deshaz", "deshacer", "ctrl z"]):
            return self._hotkey("ctrl", "z")
        if any(x in n for x in ["selecciona todo", "ctrl a"]):
            return self._hotkey("ctrl", "a")
        if n in ("pega", "pegar") or "ctrl v" in n:
            return self._hotkey("ctrl", "v")
        if n in ("copia", "copiar") or "ctrl c" in n:
            return self._hotkey("ctrl", "c")

        # ── 1. WHATSAPP WEB (antes del mapa de apps) ─────────────────────────
        if any(x in n for x in ["whatsapp web", "wsp web", "wasap web", "whatsap web", "web de whatsapp", "web wsp"]):
            webbrowser.open("https://web.whatsapp.com")
            return CommandResult(accepted=True, detail="Abriendo WhatsApp Web en el navegador")

        # ── 2. SEARCH ────────────────────────────────────────────────────────
        search_m = re.search(
            r'(?:busca|buscar|googlea|googleá|busco|necesito buscar)\s+(.+)$', n
        )
        if search_m:
            return self._open_browser(search_m.group(1).strip())

        # ── 3. BROWSER (sin término de búsqueda) ─────────────────────────────
        if any(w in n for w in _BROWSER_WORDS):
            inline = re.search(r'(?:busca|buscar)\s+(.+)$', n)
            if inline:
                return self._open_browser(inline.group(1).strip())
            return self._open_browser()

        # ── 4. YOUTUBE / MÚSICA ──────────────────────────────────────────────
        yt_m = re.search(
            r'(?:pon|toca|play|busca|reproduce)\s+(?:en\s+)?(?:youtube|musica|cancion)\s+(?:de\s+)?(.+)$', n
        ) or re.search(r'(?:youtube|musica|cancion)\s+(?:de\s+)?(.+)$', n)
        if yt_m:
            q = yt_m.group(1).strip()
            webbrowser.open(f"https://www.youtube.com/results?search_query={q.replace(' ', '+')}")
            return CommandResult(accepted=True, detail=f"Buscando en YouTube: {q}")
        if "youtube" in n:
            webbrowser.open("https://www.youtube.com")
            return CommandResult(accepted=True, detail="Abriendo YouTube")

        # ── 5. SPOTIFY ───────────────────────────────────────────────────────
        if "spotify" in n:
            r = self._match_known_app("spotify")
            if r:
                return r
            webbrowser.open("https://open.spotify.com")
            return CommandResult(accepted=True, detail="Abriendo Spotify en el navegador")

        # ── 6. CARPETAS ──────────────────────────────────────────────────────
        if any(kw in n for kw in ["carpeta", "folder", "directorio"]):
            folder_m = re.search(
                r'(?:crea|crear|nueva|haz|genera|hazme)\s+(?:una\s+)?'
                r'(?:carpeta|folder|directorio)\s+(.+)$', n
            ) or re.search(r'(?:carpeta|folder)\s+(.+)$', n)
            if folder_m:
                name = folder_m.group(1).strip()
                if len(name) > 1:
                    return self._create_folder(name)
            return self._create_folder("Nueva Carpeta")

        # ── 7. VSCODE ────────────────────────────────────────────────────────
        if any(x in n for x in ["visual studio", "vscode", "visual code", "code"]):
            return self._open_vscode()

        # ── 8. ABRIR APP (con verbo explícito) ───────────────────────────────
        open_m = re.search(
            r'^(?:abre|abrir|ejecuta|ejecutar|inicia|iniciar|pon|lanza|lanzar)\s+(.+)$', n
        )
        if open_m:
            what = open_m.group(1).strip()
            # primero intenta mapa de apps conocidas
            known = self._match_known_app(what)
            if known:
                return known
            # navegador sin artículos puede llegar aquí
            if any(w in what for w in _BROWSER_WORDS):
                return self._open_browser()
            return self._open_app(what)

        # ── 9. APP CONOCIDA sin verbo ────────────────────────────────────────
        known = self._match_known_app(n)
        if known:
            return known

        # ── 10. CONTROL DE MÁQUINA ───────────────────────────────────────────
        if any(x in n for x in ["bloquea", "bloquear", "lock", "cierra sesion", "candado"]):
            return self._lock_machine()
        if any(x in n for x in ["apaga", "apagar", "shutdown", "apagon"]):
            return self._shutdown_machine()
        if any(x in n for x in ["reinicia", "reiniciar", "restart", "reboot"]):
            return self._restart_machine()
        if any(x in n for x in ["cancela apagado", "cancela reinicio", "cancela", "aborta"]):
            return self._cancel_shutdown()
        if "desbloquea" in n:
            return self._unlock_machine()

        # ── 11. SIN COINCIDENCIA ────────────────────────────────────────────
        return CommandResult(accepted=False, detail="")

automation_service = AutomationService()


automation_service = AutomationService()
