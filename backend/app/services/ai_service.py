import base64
import copy
import hashlib
import json
from app.core.config import call_gemini
from app.utils.ai_prompt_builder import AiPromptBuilder
from app.utils.ai_response_mapper import AiResponseMapper

_analyse_cache: dict[tuple[str, str], dict] = {}
_MAX_CACHE_ITEMS = 20


async def _uebersetze_fehlende_fragen(fehlende: list[tuple[str, str, str]], sprache: str, fragen: dict) -> None:
    """Übersetzt bei umfangreichen Formularen ausgelassene Einzelfragen nachträglich in die Zielsprache."""
    if not fehlende or sprache == "Deutsch":
        return
    eintraege = [{"id": str(i), "typ": typ, "label": txt} for i, (_, typ, txt) in enumerate(fehlende)]
    prompt = (
        f'Formuliere für jedes dieser deutschen Formularfelder eine kurze, sachliche Frage auf "{sprache}" '
        f'(bei CheckBox als direkte Ja/Nein-Frage ohne deutschen Resttext). '
        f'Antworte ausschließlich als JSON {{"0": "Frage...", ...}}:\n{json.dumps(eintraege, ensure_ascii=False)}'
    )
    try:
        raw = await call_gemini(
            [{"text": prompt}],
            {"responseMimeType": "application/json", "temperature": 0.1, "thinkingConfig": {"thinkingLevel": "MINIMAL"}},
            timeout=15.0,
        )
        daten = AiResponseMapper.sicheres_json_laden(raw)
        for i, (fname, _, _) in enumerate(fehlende):
            uebersetzt = str(daten.get(str(i), "")).strip()
            if uebersetzt:
                fragen[fname] = uebersetzt
    except Exception:
        pass


async def generiere_fragen_json(pdf_bytes: bytes, extracted_fields: list, sprache: str = "Deutsch") -> dict:
    """Analysiert das leere PDF-Formular per Gemini und ordnet das Ergebnis den echten Feldnamen zu."""
    cache_key = (hashlib.sha256(pdf_bytes).hexdigest(), sprache)
    if cache_key in _analyse_cache:
        return copy.deepcopy(_analyse_cache[cache_key])

    index_map, kompakte_feldliste = AiPromptBuilder.erstelle_index_map_und_liste(extracted_fields)
    pdf_text = AiPromptBuilder.extrahiere_formulartext(pdf_bytes, extracted_fields)
    hinweis_text = AiPromptBuilder.extrahiere_hinweistext(pdf_bytes, extracted_fields, max_zeichen=2200)

    if len(pdf_text) >= 50:
        prompt = AiPromptBuilder.baue_analyse_prompt(kompakte_feldliste, sprache, pdf_text, hinweis_text)
        parts = [{"text": prompt}]
    else:
        prompt = AiPromptBuilder.baue_analyse_prompt(kompakte_feldliste, sprache)
        parts = [
            {"inlineData": {"mimeType": "application/pdf", "data": base64.b64encode(pdf_bytes).decode("ascii")}},
            {"text": prompt},
        ]

    raw_text = await call_gemini(
        parts,
        {
            "responseMimeType": "application/json",
            "temperature": 0.1,
            "thinkingConfig": {"thinkingLevel": "MINIMAL"},
        },
        timeout=30.0,
    )
    ergebnis = AiResponseMapper.mappe_ki_antwort(raw_text, extracted_fields, index_map, sprache)
    fehlende = ergebnis.pop("_fehlende_uebersetzungen", [])
    await _uebersetze_fehlende_fragen(fehlende, sprache, ergebnis["fragen"])

    if len(_analyse_cache) >= _MAX_CACHE_ITEMS:
        _analyse_cache.pop(next(iter(_analyse_cache)), None)
    _analyse_cache[cache_key] = copy.deepcopy(ergebnis)
    return ergebnis
