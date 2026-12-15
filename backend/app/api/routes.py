import asyncio
import logging
import re
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query
from fastapi.responses import Response

from app.core.config import MAX_UPLOAD_SIZE_BYTES, GeminiUnavailableError
from app.schemas.chat_schemas import ChatRequest, HelpRequest, UpdateFieldRequest, FocusFieldRequest
from app.services.session_service import SessionService
from app.services.tts_service import hole_oder_generiere_audio, starte_tts_vorab_im_hintergrund

logger = logging.getLogger(__name__)
router = APIRouter()


def _bereinige_dateiname(dateiname: str | None) -> str:
    """Bereinigt einen Dateinamen von Sonderzeichen für die Verwendung im Download-Header."""
    basis = (dateiname or "Formular.pdf").split("/")[-1].split("\\")[-1]
    sauber = re.sub(r"[^A-Za-z0-9._-]", "_", basis).strip("._")
    if not sauber:
        return "Formular.pdf"
    return sauber if sauber.lower().endswith(".pdf") else f"{sauber}.pdf"


@router.get("/api/tts")
async def text_to_speech(
    text: str = Query(..., min_length=1, max_length=2000),
    sprache: str = Query("Deutsch", max_length=32)
):
    audio_bytes = await hole_oder_generiere_audio(text, sprache)
    return Response(content=audio_bytes, media_type="audio/mpeg")


@router.post("/api/upload")
async def upload_pdf_and_start_session(file: UploadFile = File(...), sprache: str = Form(...)):
    """Prüft die hochgeladene PDF-Datei, startet die Strukturanalyse und legt eine neue Sitzung an."""
    pdf_bytes = await file.read()

    if len(pdf_bytes) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Die hochgeladene PDF-Datei überschreitet das Größenlimit.")
    if not pdf_bytes.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Bitte wähle eine gültige PDF-Datei aus.")

    try:
        return await SessionService.starte_neue_session(pdf_bytes, file.filename or "Formular.pdf", sprache)
    except GeminiUnavailableError as e:
        detail = (
            "Das Anfragelimit für Google Gemini ist erreicht. Bitte versuche es in Kürze erneut."
            if e.status_code == 429
            else "Google Gemini ist momentan ausgelastet (503). Bitte versuche es in wenigen Sekunden erneut."
        )
        raise HTTPException(status_code=e.status_code, detail=detail)
    except Exception as e:
        logger.exception("Fehler beim PDF-Upload: %s", e)
        raise HTTPException(status_code=500, detail="Bei der Analyse des Dokuments ist ein Fehler aufgetreten.")


@router.post("/api/chat")
async def process_chat(request: ChatRequest):
    session = SessionService.hole_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Die Sitzung wurde nicht gefunden.")

    ergebnis = await asyncio.to_thread(
        SessionService.verarbeite_nutzer_antwort, request.session_id, request.message
    )
    if ergebnis.get("reply"):
        starte_tts_vorab_im_hintergrund(ergebnis["reply"], session.get("sprache", request.sprache))
    return ergebnis


@router.get("/api/download/{session_id}")
def download_filled_pdf(session_id: str):
    if not SessionService.hole_session(session_id):
        raise HTTPException(status_code=404, detail="Die Sitzung wurde nicht gefunden.")

    try:
        pdf_bytes, filename = SessionService.generiere_download_pdf(session_id)
        sicherer_name = _bereinige_dateiname(filename)
        headers = {
            "Content-Disposition": f'attachment; filename="ausgefuellt_{sicherer_name}"'
        }
        return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
    except Exception as e:
        logger.exception("Fehler beim PDF-Download: %s", e)
        raise HTTPException(status_code=500, detail="Das ausgefüllte Dokument konnte nicht erstellt werden.")


@router.post("/api/help")
async def ask_field_help(request: HelpRequest):
    if not SessionService.hole_session(request.session_id):
        raise HTTPException(status_code=404, detail="Die Sitzung wurde nicht gefunden.")

    try:
        return await SessionService.erklaere_feld(
            session_id=request.session_id,
            field_id=request.field_id,
            question=request.question,
            sprache=request.sprache,
            provider=request.provider
        )
    except GeminiUnavailableError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail="Google Gemini ist momentan nicht erreichbar. Bitte nutze vorübergehend das lokale Modell (Ollama)."
        )


@router.put("/api/update-field")
async def update_field(request: UpdateFieldRequest):
    session = SessionService.hole_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Die Sitzung wurde nicht gefunden.")

    ergebnis = await asyncio.to_thread(
        SessionService.aktualisiere_feldwert,
        request.session_id,
        request.field_id,
        request.new_value
    )
    if ergebnis.get("reply"):
        starte_tts_vorab_im_hintergrund(ergebnis["reply"], session.get("sprache", "Deutsch"))
    return ergebnis


@router.post("/api/focus-field")
def focus_field(request: FocusFieldRequest):
    if not SessionService.hole_session(request.session_id):
        raise HTTPException(status_code=404, detail="Die Sitzung wurde nicht gefunden.")

    return SessionService.fokussiere_feld(request.session_id, request.field_id)


@router.delete("/api/session/{session_id}")
def delete_session(session_id: str):
    SessionService.loesche_session(session_id)
    return {"deleted": True}
