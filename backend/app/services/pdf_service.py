import base64
import pymupdf as fitz
from app.utils.field_grouper import baue_pdf_wert_mapping
from app.utils.jump_rule_extractor import JumpRuleExtractor
from app.utils.pdf_field_extractor import PdfFieldExtractor


class PdfService:
    """Überträgt die erfassten Antworten in das PDF-Dokument und erstellt Vorschau- sowie Download-Dateien."""

    @staticmethod
    def _sammle_widget_ids(fields: list, feld_namen: str | list | set | None) -> set[str]:
        ids: set[str] = set()
        if not feld_namen:
            return ids

        namen_liste = [feld_namen] if isinstance(feld_namen, str) else list(feld_namen)
        for feld_name in namen_liste:
            if not feld_name:
                continue
            ids.add(feld_name)
            for f in fields:
                if f["semanticName"] == feld_name or f["id"] == feld_name:
                    ids.add(f["id"])
                    for sub in f.get("sub_fields", []):
                        ids.add(sub["id"])
        return ids

    @staticmethod
    def _pruefe_radio_treffer(widget: fitz.Widget, ziel_wert: str) -> tuple[bool, str]:
        if not ziel_wert or ziel_wert == "Off":
            return False, "Off"

        if ziel_wert.startswith("RADIO_"):
            teile = ziel_wert.split("_", 3)
            if len(teile) == 4:
                return (widget.xref == int(teile[2])), teile[3]

        on_state = str(widget.on_state() or "Yes")
        return (on_state == ziel_wert), on_state

    @classmethod
    def _schreibe_felder_in_pdf(
        cls,
        doc: fitz.Document,
        fields: list,
        rote_ids: set[str] | None = None,
        gruene_ids: set[str] | None = None
    ) -> tuple[int, int]:
        """Schreibt alle Feldwerte in das geöffnete PDF und hebt aktive oder geänderte Felder farblich hervor."""
        field_values = baue_pdf_wert_mapping(fields)
        rote_ids = rote_ids or set()
        gruene_ids = gruene_ids or set()

        aktuelle_seite = 1
        aktuelle_y_pos = 0
        position_gesetzt = False

        for page in doc:
            radio_aktiv = []
            radio_inaktiv = []

            for widget in page.widgets():
                fname = widget.field_name
                if not fname:
                    continue

                hat_wert = fname in field_values
                ist_rot = fname in rote_ids
                ist_gruen = fname in gruene_ids
                ist_radio = widget.field_type == fitz.PDF_WIDGET_TYPE_RADIOBUTTON

                if not (hat_wert or ist_rot or ist_gruen):
                    continue

                if ist_rot:
                    widget.border_color = (1, 0, 0)
                    widget.border_width = 2
                    widget.border_style = "S"
                    widget.border_dashes = None
                    if not position_gesetzt and not gruene_ids:
                        aktuelle_seite = page.number + 1
                        aktuelle_y_pos = max(0, int(widget.rect.y0 - 120))
                        position_gesetzt = True
                elif ist_gruen:
                    widget.border_color = None
                    widget.border_width = 0
                    widget.border_style = "S"
                    widget.border_dashes = None
                    page.draw_rect(
                        widget.rect,
                        color=(0.082, 0.502, 0.239),
                        width=2.0,
                        dashes="[4 2] 0",
                        overlay=True,
                    )
                    if not position_gesetzt:
                        aktuelle_seite = page.number + 1
                        aktuelle_y_pos = max(0, int(widget.rect.y0 - 120))
                        position_gesetzt = True
                elif hat_wert:
                    widget.border_color = None
                    widget.border_width = 0
                    widget.border_style = "S"
                    widget.border_dashes = None

                if ist_radio:
                    if hat_wert:
                        ziel_wert = str(field_values[fname] or "")
                        treffer, on_state = cls._pruefe_radio_treffer(widget, ziel_wert)
                        if treffer:
                            radio_aktiv.append((widget, on_state))
                        else:
                            radio_inaktiv.append(widget)
                    else:
                        widget.update()
                else:
                    if hat_wert:
                        widget.field_value = str(field_values[fname])
                    widget.update()

            for widget, _ in radio_aktiv:
                widget.field_value = True
                widget.update()

            for widget in radio_inaktiv:
                widget.field_value = False
                widget.update()

        return aktuelle_seite, aktuelle_y_pos

    @classmethod
    def generiere_live_pdf(
        cls,
        session: dict,
        aktuelles_feld_name: str | list | None = None,
        gruenes_feld_name: str | list | None = None
    ) -> tuple[str, int, int]:
        doc = fitz.open("pdf", session["original_pdf"])
        try:
            rote_ids = cls._sammle_widget_ids(session["fields"], aktuelles_feld_name)
            gruene_ids = cls._sammle_widget_ids(session["fields"], gruenes_feld_name)
            aktuelle_seite, aktuelle_y_pos = cls._schreibe_felder_in_pdf(doc, session["fields"], rote_ids, gruene_ids)
            pdf_bytes = doc.write()
        finally:
            doc.close()

        return base64.b64encode(pdf_bytes).decode("utf-8"), aktuelle_seite, aktuelle_y_pos

    @staticmethod
    def _entferne_xfa_schicht(doc: fitz.Document) -> None:
        """Entfernt eine vorhandene XFA-Schicht aus dem AcroForm-Katalog, damit Desktop-Viewer AcroForm-Werte anzeigen."""
        ac_type, ac_val = doc.xref_get_key(doc.pdf_catalog(), "AcroForm")
        if ac_type == "xref":
            acro_xref = int(ac_val.split()[0])
            xfa_type, _ = doc.xref_get_key(acro_xref, "XFA")
            if xfa_type != "null":
                doc.xref_set_key(acro_xref, "XFA", "null")

    @classmethod
    def erzeuge_finales_pdf(cls, session: dict) -> bytes:
        doc = fitz.open("pdf", session["original_pdf"])
        try:
            cls._schreibe_felder_in_pdf(doc, session["fields"])
            cls._entferne_xfa_schicht(doc)
            return doc.write()
        finally:
            doc.close()


extrahiere_pdf_daten = PdfFieldExtractor.extrahiere_felder
ermittle_pdf_sprung_ziele = JumpRuleExtractor.ermittle_aus_pdf_text
generiere_live_pdf = PdfService.generiere_live_pdf
erzeuge_finales_pdf = PdfService.erzeuge_finales_pdf
