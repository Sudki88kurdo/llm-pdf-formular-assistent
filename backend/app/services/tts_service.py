import asyncio
import logging
import re
import edge_tts
from app.core.config import TTS_CACHE_MAX_ITEMS

logger = logging.getLogger(__name__)

VOICES = {
    "Deutsch": "de-DE-KatjaNeural",
    "Arabisch": "ar-SA-ZariyahNeural",
    "Türkisch": "tr-TR-EmelNeural",
    "Englisch": "en-US-JennyNeural"
}

_tts_cache: dict[tuple[str, str], bytes] = {}
_tts_tasks: dict[tuple[str, str], asyncio.Task] = {}

ABKUERZUNGEN_DE = {
    r'\bTT\.MM\.JJJJ\b': 'Tag Punkt Monat Punkt Jahr',
    r'\bNr\.': 'Nummer',
    r'\bggf\.': 'gegebenenfalls',
    r'\bbzw\.': 'beziehungsweise',
    r'\bz\.\s*B\.': 'zum Beispiel',
    r'\binkl\.': 'inklusive',
    r'\bStr\.': 'Straße',
    r'\bca\.': 'circa',
    r'\bu\.\s*a\.': 'unter anderem',
}


def _speichere_im_cache(cache_key: tuple[str, str], audio_bytes: bytes) -> None:
    if not audio_bytes:
        return
    if cache_key not in _tts_cache and len(_tts_cache) >= TTS_CACHE_MAX_ITEMS:
        aeltester_key = next(iter(_tts_cache))
        _tts_cache.pop(aeltester_key, None)
    _tts_cache[cache_key] = audio_bytes


def bereinige_text_fuer_tts(text: str, sprache: str = "Deutsch") -> str:
    """Bereitet einen Anzeigetext durch Entfernen von Auszeichnungen und Ausschreiben von Abkürzungen für die Sprachausgabe auf."""
    clean = re.sub(r'<[^>]*>', ' ', text)
    clean = re.sub(r'[*#_~`>|•\-]{2,}', ' ', clean)
    clean = re.sub(r'[*#_~`]', '', clean)
    clean = re.sub(r'[\U00010000-\U0010ffff\u2600-\u27bf]', '', clean)

    if sprache == "Arabisch":
        clean = re.sub(r'\([A-Za-zÄÖÜäöüß0-9\-\.\s/_:]+\)', ' ', clean)
        clean = re.sub(r'[A-Za-zÄÖÜäöüß]{2,}[\-\.]?[A-Za-zÄÖÜäöüß]*', ' ', clean)

    clean = re.sub(r'\(([A-Za-zÄÖÜäöüß]+)-\)\s*([A-Za-zÄÖÜäöüß]+)', lambda m: m.group(1) + m.group(2).lower(), clean)
    clean = re.sub(r'(\w+)\(([a-zäöüß]{1,3})\)', r'\1\2', clean)
    clean = re.sub(r'(\w+)-\s+', r'\1 ', clean)
    clean = re.sub(r'(\w)-(\w)', r'\1 \2', clean)
    clean = re.sub(r'\s*/\s*', ', ', clean)

    if sprache == "Deutsch":
        for muster, ersatz in ABKUERZUNGEN_DE.items():
            clean = re.sub(muster, ersatz, clean, flags=re.IGNORECASE)
    else:
        clean = re.sub(r'\b(TT\.MM\.JJJJ|DD\.MM\.YYYY|GG\.AA\.YYYY)\b', '', clean)

    clean = re.sub(r'([?.!؟])\s*[?.!]+', r'\1', clean)

    return re.sub(r'\s+', ' ', clean).strip()


async def _lade_audio_von_edge(clean_text: str, sprache: str) -> bytes:
    voice = VOICES.get(sprache, "de-DE-KatjaNeural")
    communicate = edge_tts.Communicate(text=clean_text, voice=voice, rate="-2%")

    daten = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            daten.extend(chunk["data"])

    return bytes(daten)


def _beende_hintergrund_task(cache_key: tuple[str, str], task: asyncio.Task) -> None:
    _tts_tasks.pop(cache_key, None)
    if task.cancelled():
        return
    exc = task.exception()
    if exc:
        logger.warning("Sprachausgabe im Hintergrund fehlgeschlagen: %s", exc)
        return
    _speichere_im_cache(cache_key, task.result())


def _hole_oder_starte_task(clean: str, sprache: str, cache_key: tuple[str, str]) -> asyncio.Task:
    task = _tts_tasks.get(cache_key)
    if task is None:
        task = asyncio.create_task(_lade_audio_von_edge(clean, sprache))
        _tts_tasks[cache_key] = task
        task.add_done_callback(lambda t, k=cache_key: _beende_hintergrund_task(k, t))
    return task


async def hole_oder_generiere_audio(text: str, sprache: str = "Deutsch") -> bytes:
    """Liefert gecachtes Audio oder erzeugt es neu über Edge TTS."""
    clean = bereinige_text_fuer_tts(text, sprache)
    if not clean:
        return b""

    cache_key = (clean, sprache)
    if cache_key in _tts_cache:
        return _tts_cache[cache_key]

    audio_bytes = await _hole_oder_starte_task(clean, sprache, cache_key)
    _speichere_im_cache(cache_key, audio_bytes)
    return audio_bytes


def starte_tts_vorab_im_hintergrund(text: str, sprache: str = "Deutsch") -> None:
    clean = bereinige_text_fuer_tts(text, sprache)
    if not clean:
        return

    cache_key = (clean, sprache)
    if cache_key in _tts_cache or cache_key in _tts_tasks:
        return

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return

    _hole_oder_starte_task(clean, sprache, cache_key)
