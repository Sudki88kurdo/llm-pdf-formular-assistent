import logging
import os
from pathlib import Path
import httpx
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY:
    raise RuntimeError(
        "Die Umgebungsvariable GOOGLE_API_KEY fehlt. "
        "Bitte lege im Ordner backend eine Datei .env an."
    )

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
GEMINI_MODELS = list(dict.fromkeys([
    GEMINI_MODEL,
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
]))
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiUnavailableError(RuntimeError):
    """Fehlerklasse für den Fall, dass keines der konfigurierten Gemini-Modelle antwortet."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code


async def call_gemini(parts: list[dict], generation_config: dict, timeout: float = 30.0) -> str:
    """Sendet eine Anfrage an die Gemini-REST-Schnittstelle und wechselt bei Ausfällen auf Ersatzmodelle."""
    last_status, last_msg = 503, "Alle Gemini-Modelle sind momentan nicht erreichbar."

    async with httpx.AsyncClient(timeout=timeout, headers={"x-goog-api-key": GOOGLE_API_KEY}) as client:
        for name in GEMINI_MODELS:
            url = f"{GEMINI_API_BASE}/{name}:generateContent"
            cfg = dict(generation_config)
            if "3.8" in name and cfg.get("thinkingConfig", {}).get("thinkingLevel") == "MINIMAL":
                cfg["thinkingConfig"] = {"thinkingLevel": "LOW"}
            try:
                res = await client.post(
                    url,
                    json={"contents": [{"parts": parts}], "generationConfig": cfg},
                )
                if res.status_code == 400 and "thinkingConfig" in cfg:
                    cfg.pop("thinkingConfig", None)
                    res = await client.post(
                        url,
                        json={"contents": [{"parts": parts}], "generationConfig": cfg},
                    )
                if res.status_code == 200:
                    data = res.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"]

                last_status = res.status_code
                last_msg = res.text[:200]
                if res.status_code in (429, 500, 502, 503, 504, 404):
                    logger.warning("Gemini '%s' meldet HTTP %s, wechsle auf Ersatzmodell.", name, res.status_code)
                    continue
                res.raise_for_status()
            except httpx.TimeoutException:
                last_status, last_msg = 504, f"Zeitüberschreitung bei {name}"
                logger.warning("Gemini '%s' überschreitet das Zeitlimit (%.0fs), wechsle auf Ersatzmodell.", name, timeout)

    raise GeminiUnavailableError(429 if last_status == 429 else 503, last_msg)


FRONTEND_ORIGINS = [
    o.strip()
    for o in os.getenv("FRONTEND_ORIGINS", "http://localhost:4200").split(",")
    if o.strip()
]

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

MAX_UPLOAD_SIZE_BYTES = int(os.getenv("MAX_UPLOAD_SIZE_MB", "20")) * 1024 * 1024
SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "7200"))
TTS_CACHE_MAX_ITEMS = int(os.getenv("TTS_CACHE_MAX_ITEMS", "100"))
