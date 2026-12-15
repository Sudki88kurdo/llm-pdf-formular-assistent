import pymupdf as fitz
from app.utils.field_grouper import berechne_kaestchen_laenge, gruppiere_kaestchen_felder


class PdfFieldExtractor:
    """Liest alle ausfüllbaren Eingabefelder mitsamt Position und gedruckter Beschriftung aus einem PDF-Dokument aus."""

    @staticmethod
    def _lese_label_neben_widget(page: fitz.Page, rect: fitz.Rect, max_zeilen: int = 3) -> str:
        such_rechts = fitz.Rect(rect.x1 - 2, rect.y0 - 2, min(page.rect.width, rect.x1 + 340), rect.y1 + 12)
        text = page.get_text("text", clip=such_rechts).strip()

        if not text:
            such_links = fitz.Rect(max(0, rect.x0 - 260), rect.y0 - 6, rect.x0 + 2, rect.y1 + 8)
            text = page.get_text("text", clip=such_links).strip()

        if not text:
            return ""

        zeilen = [" ".join(z.split()) for z in text.splitlines() if z.strip()]
        return " ".join(zeilen[:max_zeilen])

    @staticmethod
    def _lese_label_ueber_widget(page: fitz.Page, rect: fitz.Rect, alle_rects: list[fitz.Rect]) -> str:
        """Ermittelt die Spaltenüberschrift unmittelbar über der ersten Zeile eines Tabellenfeldes."""
        oberkante = max(0.0, rect.y0 - 30.0)
        for anderes in alle_rects:
            if anderes == rect:
                continue
            x_ueberlappt = min(rect.x1, anderes.x1) - max(rect.x0, anderes.x0) > 8.0
            if x_ueberlappt and oberkante <= anderes.y1 <= rect.y0 + 1.0:
                oberkante = max(oberkante, anderes.y1 + 1.0)
        if rect.y0 - oberkante < 8.0:
            return ""
        such_oben = fitz.Rect(max(0.0, rect.x0 - 2.0), oberkante, min(page.rect.width, rect.x1 + 2.0), max(0.0, rect.y0 - 1.0))
        text = page.get_text("text", clip=such_oben).strip()
        if not text:
            return ""
        zeilen = [" ".join(z.split()) for z in text.splitlines() if z.strip()]
        ergebnis = " ".join(zeilen[:3])
        return ergebnis if len(ergebnis) <= 95 else ""

    @staticmethod
    def _ist_tabellen_oder_generisches_textfeld(fname: str) -> bool:
        fl = fname.lower()
        return any(w in fl for w in ("zelle", "zeile", "tabelle", "table", "spalte", "cell", "row", "col"))

    @classmethod
    def _baue_radio_option(cls, page: fitz.Page, widget: fitz.Widget, opt_idx: int) -> dict:
        raw_on = widget.on_state()
        on_val = str(raw_on) if (raw_on and raw_on is not True) else "Yes"
        unique_token = f"RADIO_{opt_idx}_{widget.xref}_{on_val}"
        label = cls._lese_label_neben_widget(page, widget.rect, max_zeilen=1) or (
            on_val if on_val != "Yes" else f"Option {opt_idx + 1}"
        )
        return {
            "value": unique_token,
            "on_state": on_val,
            "xref": widget.xref,
            "label": label,
            "y0": round(widget.rect.y0, 1)
        }

    @staticmethod
    def _sortiere_widgets_visuell(widgets: list[fitz.Widget]) -> list[fitz.Widget]:
        """Sortiert die Formularfelder zeilenweise von oben nach unten sowie innerhalb einer Zeile von links nach rechts."""
        gueltig = [w for w in widgets if w.field_name and w.field_type != fitz.PDF_WIDGET_TYPE_BUTTON]
        nach_y = sorted(gueltig, key=lambda w: ((w.rect.y0 + w.rect.y1) * 0.5, w.rect.x0))
        zeilen: list[list] = []
        for w in nach_y:
            yc = (w.rect.y0 + w.rect.y1) * 0.5
            if zeilen and abs(yc - zeilen[-1][0]) <= 7.5:
                zeilen[-1][1].append(w)
            else:
                zeilen.append([yc, [w]])
        return [w for _, gruppe in zeilen for w in sorted(gruppe, key=lambda item: item.rect.x0)]

    @classmethod
    def extrahiere_felder(cls, pdf_bytes: bytes) -> list[dict]:
        """Extrahiert alle ausfüllbaren PDF-Felder in visueller Lesereihenfolge und fasst Teilkästchen zusammen."""
        doc = fitz.open("pdf", pdf_bytes)
        raw_fields = []
        gesehene_felder: dict[str, dict] = {}

        try:
            for page in doc:
                seiten_widgets = cls._sortiere_widgets_visuell(list(page.widgets()))
                text_rects = [w.rect for w in seiten_widgets if w.field_type == fitz.PDF_WIDGET_TYPE_TEXT]
                for widget in seiten_widgets:
                    fname = widget.field_name

                    if widget.field_type == fitz.PDF_WIDGET_TYPE_RADIOBUTTON:
                        existing = gesehene_felder.get(fname)
                        opt_idx = len(existing["radio_options"]) if existing else 0
                        opt_eintrag = cls._baue_radio_option(page, widget, opt_idx)

                        if existing:
                            existing["radio_options"].append(opt_eintrag)
                            continue

                        eintrag = {
                            "id": fname,
                            "semanticName": fname,
                            "type": "RadioButton",
                            "page": page.number + 1,
                            "x0": round(widget.rect.x0, 1),
                            "y0": round(widget.rect.y0, 1),
                            "value": None,
                            "radio_options": [opt_eintrag],
                            "_rect": widget.rect,
                            "_maxlen": None
                        }
                        gesehene_felder[fname] = eintrag
                        raw_fields.append(eintrag)
                        continue

                    if fname in gesehene_felder:
                        continue

                    pdf_label = ""
                    if widget.field_type == fitz.PDF_WIDGET_TYPE_CHECKBOX:
                        pdf_label = cls._lese_label_neben_widget(page, widget.rect, max_zeilen=3)
                        if "ankreuzen und an" in pdf_label.lower():
                            continue
                    elif widget.field_type == fitz.PDF_WIDGET_TYPE_TEXT and cls._ist_tabellen_oder_generisches_textfeld(fname):
                        pdf_label = cls._lese_label_ueber_widget(page, widget.rect, text_rects)

                    eintrag = {
                        "id": fname,
                        "semanticName": fname,
                        "type": widget.field_type_string,
                        "page": page.number + 1,
                        "x0": round(widget.rect.x0, 1),
                        "y0": round(widget.rect.y0, 1),
                        "value": None,
                        "pdf_label": pdf_label,
                        "_rect": widget.rect,
                        "_maxlen": berechne_kaestchen_laenge(widget)
                    }
                    gesehene_felder[fname] = eintrag
                    raw_fields.append(eintrag)
        finally:
            doc.close()

        return gruppiere_kaestchen_felder(raw_fields)
