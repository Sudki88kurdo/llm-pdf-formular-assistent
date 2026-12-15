import uuid
from app.core.state import speichere_session, hole_session, loesche_session
from app.services.ai_service import generiere_fragen_json
from app.services.form_logic_service import FormLogicService
from app.services.help_service import beantworte_verstaendnisfrage
from app.services.pdf_service import (
    extrahiere_pdf_daten,
    ermittle_pdf_sprung_ziele,
    generiere_live_pdf,
    erzeuge_finales_pdf
)
from app.services.tts_service import starte_tts_vorab_im_hintergrund
from app.utils.ai_prompt_builder import AiPromptBuilder


class SessionService:
    """Koordiniert die Dokumentanalyse, die Dialogsteuerung, die PDF-Erzeugung und die Sprachausgabe."""

    INTRO_LABELS = {
        "Deutsch": "Überblick",
        "Arabisch": "معلومات",
        "Türkisch": "Bilgi",
        "Englisch": "Overview",
    }

    KEINE_FELDER_HINWEIS = {
        "Deutsch": (
            "Es tut mir leid, bei diesem Dokument kann ich leider nicht weiterhelfen. "
            "Das PDF enthält keine ausfüllbaren Formularfelder (z. B. bei einem gescannten Dokument). "
            "Bitte lade ein ausfüllbares PDF-Formular hoch."
        ),
        "Arabisch": (
            "عذراً، لا يمكنني المساعدة في تعبئة هذا المستند. "
            "لا يحتوي ملف PDF هذا على حقول استمارة قابلة للتعبئة (مثل المستندات الممسوحة ضوئياً). "
            "يرجى رفع استمارة PDF قابلة للتعبئة."
        ),
        "Türkisch": (
            "Üzgünüm, bu belge için yardımcı olamıyorum. "
            "Bu PDF dosyasında doldurulabilir form alanı bulunmuyor (örneğin taranmış bir belge olabilir). "
            "Lütfen doldurulabilir bir PDF formu yükleyin."
        ),
        "Englisch": (
            "I am sorry, I cannot help with this document. "
            "This PDF does not contain any fillable form fields (for example, it may be a scanned document). "
            "Please upload a fillable PDF form."
        ),
    }

    @staticmethod
    def _naechster_dialogschritt(session: dict, preload_tts: bool = True) -> dict:
        step = FormLogicService.ermittle_naechste_frage(session)
        if preload_tts:
            starte_tts_vorab_im_hintergrund(step["reply"], session.get("sprache", "Deutsch"))
        pdf_b64, active_page, active_y = generiere_live_pdf(session, aktuelles_feld_name=step["pdf_fokus_feld"])

        return {
            "reply": step["reply"],
            "fields": session["fields"],
            "is_complete": session["is_complete"],
            "current_field_id": step["chat_field_id"],
            "options": step.get("options"),
            "multi_select": step.get("multi_select", False),
            "pdf_base64": pdf_b64,
            "active_page": active_page,
            "active_y": active_y
        }

    @classmethod
    async def starte_neue_session(cls, pdf_bytes: bytes, filename: str, sprache: str) -> dict:
        """Liest alle Formularfelder aus, lässt die Struktur analysieren und legt eine neue Sitzung an."""
        session_id = str(uuid.uuid4())
        extracted_fields = extrahiere_pdf_daten(pdf_bytes)

        if not extracted_fields:
            hinweis = cls.KEINE_FELDER_HINWEIS.get(sprache, cls.KEINE_FELDER_HINWEIS["Deutsch"])
            return {
                "session_id": session_id, "filename": filename, "fields": [],
                "reply": hinweis,
                "current_field_id": None, "pdf_base64": None, "active_page": 1, "active_y": 0
            }

        ki_daten = await generiere_fragen_json(pdf_bytes, extracted_fields, sprache)
        pdf_sprung_regeln = ermittle_pdf_sprung_ziele(pdf_bytes, extracted_fields)
        ki_daten.setdefault("skip_regeln", []).extend(pdf_sprung_regeln)

        fields, bloecke, cb_gruppen = FormLogicService.bereite_struktur_vor(extracted_fields, ki_daten, sprache)

        session_data = {
            "original_pdf": pdf_bytes,
            "fields": fields,
            "is_complete": False,
            "filename": filename,
            "sprache": sprache,
            "ki_einleitung": ki_daten.get("einleitung", ""),
            "pdf_hinweise": AiPromptBuilder.extrahiere_hinweistext(pdf_bytes, extracted_fields, max_zeichen=0),
            "help_history": {"local": [], "cloud": []},
            "ki_abschnitte": dict(ki_daten.get("abschnitte", {})),
            "ki_fragen": ki_daten.get("fragen", {}),
            "ki_abschluss": ki_daten.get("abschluss", "Alle Fragen sind beantwortet. Bitte lade das PDF herunter."),
            "checkbox_gruppen": cb_gruppen,
            "ausschluss_logik": ki_daten.get("ausschluss_logik", []),
            "skip_regeln": ki_daten.get("skip_regeln", []),
            "wiederholungs_bloecke": bloecke,
            "offene_block_frage": None,
            "offene_cb_gruppe": None
        }

        speichere_session(session_id, session_data)

        schritt = cls._naechster_dialogschritt(session_data, preload_tts=False)
        info_wort = cls.INTRO_LABELS.get(sprache, cls.INTRO_LABELS["Deutsch"])
        einleitung_text = f"**{info_wort}:** {ki_daten['einleitung']}" if ki_daten.get("einleitung") else ""
        if einleitung_text:
            starte_tts_vorab_im_hintergrund(einleitung_text, sprache)
        starte_tts_vorab_im_hintergrund(schritt["reply"], sprache)

        return {"session_id": session_id, "filename": filename, "intro": einleitung_text, **schritt}

    @classmethod
    def verarbeite_nutzer_antwort(cls, session_id: str, user_text: str) -> dict:
        session = hole_session(session_id)
        FormLogicService.verarbeite_eingabe(session, user_text)
        return cls._naechster_dialogschritt(session)

    @classmethod
    def fokussiere_feld(cls, session_id: str, field_id: str | None = None) -> dict:
        session = hole_session(session_id)
        if not field_id:
            fokus_felder = next((f["semanticName"] for f in session["fields"] if f["value"] is None), None)
        else:
            fokus_felder = FormLogicService.loese_gruppen_felder_auf(session, field_id)

        pdf_b64, active_page, active_y = generiere_live_pdf(session, aktuelles_feld_name=fokus_felder)
        return {"pdf_base64": pdf_b64, "active_page": active_page, "active_y": active_y}

    @classmethod
    def aktualisiere_feldwert(cls, session_id: str, field_id: str, new_value: str) -> dict:
        """Leitet eine nachträgliche Antwortänderung an die passende Bearbeitungsmethode weiter."""
        session = hole_session(session_id)
        clean_text = new_value.strip()

        if field_id.startswith("__BLOCK_"):
            return cls._aktualisiere_block_feld(session, field_id, clean_text)
        if field_id.startswith("__CBGROUP_"):
            return cls._aktualisiere_gruppen_feld(session, field_id, clean_text)
        return cls._aktualisiere_einzelfeld(session, field_id, clean_text)

    @classmethod
    def _aktualisiere_block_feld(cls, session: dict, field_id: str, clean_text: str) -> dict:
        fehler = FormLogicService.aktualisiere_block_antwort(session, field_id, clean_text)
        if fehler:
            return {"valid": False, "error": fehler, "fields": session["fields"]}
        return {
            "valid": True, "error": None, "is_block_update": True, "needs_next_question": True,
            **cls._naechster_dialogschritt(session)
        }

    @classmethod
    def _aktualisiere_gruppen_feld(cls, session: dict, field_id: str, clean_text: str) -> dict:
        vorher_offen = next((f["semanticName"] for f in session["fields"] if f["value"] is None), None)
        gruppen_feld_ids = FormLogicService.aktualisiere_checkbox_gruppe(session, field_id, clean_text)
        return cls._baue_edit_antwort(session, vorher_offen, gruenes_feld=gruppen_feld_ids)

    @classmethod
    def _aktualisiere_einzelfeld(cls, session: dict, field_id: str, clean_text: str) -> dict:
        vorher_offen = next((f["semanticName"] for f in session["fields"] if f["value"] is None), None)
        ziel_feld = next((f for f in session["fields"] if f["semanticName"] == field_id or f["id"] == field_id), None)

        if ziel_feld:
            if not clean_text:
                if ziel_feld.get("type") == "CheckBox":
                    FormLogicService.setze_feldwert_und_autoskip(session, ziel_feld, "Nein", ist_bearbeitung=True)
                else:
                    ziel_feld["value"] = ""
            else:
                fehler, wert = FormLogicService.validiere_eingabe(session, ziel_feld, clean_text)
                if fehler:
                    return {"valid": False, "error": fehler, "fields": session["fields"]}
                FormLogicService.setze_feldwert_und_autoskip(session, ziel_feld, wert, ist_bearbeitung=True)

        return cls._baue_edit_antwort(session, vorher_offen, gruenes_feld=field_id)

    @classmethod
    def _baue_edit_antwort(cls, session: dict, vorher_offen: str | None, gruenes_feld: str | list) -> dict:
        nachher_offen = next((f["semanticName"] for f in session["fields"] if f["value"] is None), None)
        session["is_complete"] = (nachher_offen is None)

        if vorher_offen != nachher_offen:
            session["offene_block_frage"] = None
            session["offene_cb_gruppe"] = None
            return {
                "valid": True, "error": None, "is_block_update": False, "needs_next_question": True,
                **cls._naechster_dialogschritt(session)
            }

        pdf_b64, active_page, active_y = generiere_live_pdf(
            session, aktuelles_feld_name=nachher_offen, gruenes_feld_name=gruenes_feld
        )
        return {
            "valid": True, "error": None, "is_block_update": False, "needs_next_question": False,
            "is_complete": session["is_complete"], "fields": session["fields"],
            "pdf_base64": pdf_b64, "active_page": active_page, "active_y": active_y
        }

    @classmethod
    async def erklaere_feld(cls, session_id: str, field_id: str, question: str, sprache: str, provider: str) -> dict:
        session = hole_session(session_id)
        echtes_feld = FormLogicService.loese_fokus_feld_auf(session, field_id) or field_id
        aktuelle_frage = cls._ermittle_hilfefrage(session, field_id, echtes_feld)
        feld_obj = next(
            (f for f in session["fields"] if f["semanticName"] == echtes_feld or f["id"] == echtes_feld),
            None,
        )
        modus = "cloud" if provider == "cloud" else "local"
        verlauf_speicher = session.setdefault("help_history", {"local": [], "cloud": []}).setdefault(modus, [])

        erklaerung = await beantworte_verstaendnisfrage(
            echtes_feld,
            aktuelle_frage,
            question,
            sprache,
            modus,
            einleitung=session.get("ki_einleitung", ""),
            pdf_label=(feld_obj or {}).get("pdf_label", ""),
            pdf_hinweise=session.get("pdf_hinweise", ""),
            verlauf=verlauf_speicher[-4:],
        )

        if erklaerung and not erklaerung.startswith("Das lokale Modell über Ollama ist derzeit nicht erreichbar"):
            verlauf_speicher.append({"role": "user", "feld": echtes_feld, "text": question})
            verlauf_speicher.append({"role": "assistant", "feld": echtes_feld, "text": erklaerung})
            if len(verlauf_speicher) > 6:
                del verlauf_speicher[:-6]

        return {"reply": erklaerung, "provider": modus}

    @staticmethod
    def _ermittle_hilfefrage(session: dict, field_id: str, echtes_feld: str) -> str:
        fallback = session["ki_fragen"].get(echtes_feld, echtes_feld)
        try:
            if field_id.startswith("__CBGROUP_"):
                g_idx = int(field_id.strip("_").split("_")[1])
                return session["checkbox_gruppen"][g_idx].get("frage") or fallback
            if field_id.startswith("__BLOCK_"):
                teile = field_id.strip("_").split("_")
                block = session["wiederholungs_bloecke"][int(teile[1])]
                e_idx = int(teile[2])
                return (block.get("startfrage") if e_idx == 0 and block.get("startfrage") else block.get("zwischenfrage")) or fallback
        except (IndexError, ValueError, KeyError):
            pass
        return fallback

    @staticmethod
    def hole_session(session_id: str) -> dict | None:
        return hole_session(session_id)

    @staticmethod
    def loesche_session(session_id: str) -> bool:
        return loesche_session(session_id)

    @classmethod
    def generiere_download_pdf(cls, session_id: str) -> tuple[bytes, str]:
        session = hole_session(session_id)
        return erzeuge_finales_pdf(session), session.get("filename", "Formular.pdf")
