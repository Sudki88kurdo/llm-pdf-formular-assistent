import re
import pymupdf as fitz


class JumpRuleExtractor:
    """Erkennt Sprunghinweise in PDF-Formularen anhand von Positionen sowie Beschriftungen und bereinigt Duplikate."""

    SPRUNG_REGEX = re.compile(
        r"weiter\s+(?:mit|bei|zu|auf)\s+(?:dem\s+|der\s+)?(abschnitt|punkt|nr\.?|nummer|frage|teil|buchstabe|ziffer)\s*([a-z0-9]+)",
        re.IGNORECASE
    )

    @staticmethod
    def _ist_negativer_sprung(text: str, match_start: int) -> str:
        negativ = bool(re.search(r"(?:wenn|falls)\s+(?:nein|nicht)\b", text[:match_start], re.IGNORECASE))
        return "Nein" if negativ else "Ja"

    @classmethod
    def ermittle_aus_pdf_text(cls, pdf_bytes: bytes, fields: list) -> list[dict]:
        """Ermittelt Zielabschnitte über Seiten- und Höhenkoordinaten im Dokumenttext und leitet Überspringregeln ab."""
        doc = fitz.open("pdf", pdf_bytes)
        text_zeilen = []
        try:
            for page_idx, page in enumerate(doc):
                page_num = page_idx + 1
                for block in page.get_text("dict").get("blocks", []):
                    for line in block.get("lines", []):
                        spans_text = "".join(s.get("text", "") for s in line.get("spans", [])).strip()
                        if spans_text:
                            y0 = line.get("bbox", [0, 0, 0, 0])[1]
                            text_zeilen.append((page_num, round(y0, 1), " ".join(spans_text.split())))
        finally:
            doc.close()

        sprung_regeln = []
        for f in fields:
            if f.get("type") not in ("CheckBox", "RadioButton"):
                continue

            kandidaten = cls._sammle_kandidaten_mit_position(f)
            for label_text, start_page, start_y, radio_val in kandidaten:
                match = cls.SPRUNG_REGEX.search(label_text)
                if not match:
                    continue

                ziel_typ = match.group(1).lower().rstrip(".")
                ziel_token = match.group(2).strip()
                trigger_wert = cls._ist_negativer_sprung(label_text, match.start())

                heading_re = re.compile(
                    rf"^(?:{re.escape(ziel_typ)}\s+{re.escape(ziel_token)}\b|{re.escape(ziel_token)}[\.\)\:\s])",
                    re.IGNORECASE
                )
                ziel_pos = next(
                    ((p, y) for p, y, txt in text_zeilen if (p, y) > (start_page, start_y + 2) and heading_re.match(txt)),
                    None
                )
                if not ziel_pos:
                    continue

                zwischen_ids = [
                    other["semanticName"]
                    for other in fields
                    if other["semanticName"] != f["semanticName"]
                    and (start_page, start_y) < (other.get("page", 1), other.get("y0", 0)) < ziel_pos
                ]
                if zwischen_ids:
                    regel = {"wenn_feld": f["semanticName"], "wert": trigger_wert, "ueberspringe": zwischen_ids}
                    if radio_val:
                        regel["radio_value"] = radio_val
                    sprung_regeln.append(regel)

        return sprung_regeln

    @staticmethod
    def _sammle_kandidaten_mit_position(feld: dict) -> list[tuple[str, int, float, str | None]]:
        kandidaten = []
        if feld.get("type") == "CheckBox" and feld.get("pdf_label"):
            kandidaten.append((feld["pdf_label"], feld.get("page", 1), feld.get("y0", 0), None))
        elif feld.get("type") == "RadioButton":
            for opt in feld.get("radio_options", []):
                if opt.get("label"):
                    kandidaten.append((opt["label"], feld.get("page", 1), opt.get("y0", feld.get("y0", 0)), opt.get("value")))
        return kandidaten

    @classmethod
    def ergaenze_aus_labels(cls, fields: list, ki_daten: dict) -> None:
        abschnitte = ki_daten.get("abschnitte", {})
        fragen = ki_daten.get("fragen", {})
        skip_regeln = ki_daten.setdefault("skip_regeln", [])

        for idx, f in enumerate(fields):
            if f.get("type") not in ("CheckBox", "RadioButton"):
                continue

            suchtexte = []
            if f.get("type") == "CheckBox":
                roh = f"{f.get('pdf_label', '')} {f['semanticName']}".strip()
                if roh:
                    suchtexte.append((roh, None))
            else:
                for opt in f.get("radio_options", []):
                    if opt.get("label"):
                        suchtexte.append((opt["label"], opt.get("value")))

            for text, radio_val in suchtexte:
                match = cls.SPRUNG_REGEX.search(text)
                if not match:
                    continue

                ziel_typ = match.group(1).lower().rstrip(".")
                ziel_token = match.group(2).upper()
                trigger_wert = cls._ist_negativer_sprung(text, match.start())

                ziel_idx = cls._finde_ziel_index(fields, idx + 1, ziel_typ, ziel_token, abschnitte, fragen)
                if ziel_idx is not None and ziel_idx > idx + 1:
                    zwischen_ids = [
                        fields[k]["semanticName"]
                        for k in range(idx + 1, ziel_idx)
                        if fields[k]["semanticName"] != f["semanticName"]
                    ]
                    if zwischen_ids:
                        regel = {"wenn_feld": f["semanticName"], "wert": trigger_wert, "ueberspringe": zwischen_ids}
                        if radio_val:
                            regel["radio_value"] = radio_val
                        skip_regeln.append(regel)

    @staticmethod
    def _finde_ziel_index(
        fields: list, start_idx: int, ziel_typ: str, ziel_token: str, abschnitte: dict, fragen: dict
    ) -> int | None:
        token_re = re.compile(rf"(?:^|\b|\*){re.escape(ziel_token)}(?:[\.\)\:\s\b]|$)", re.IGNORECASE)
        kombi_re = re.compile(rf"{re.escape(ziel_typ)}\s*{re.escape(ziel_token)}\b", re.IGNORECASE)

        for k in range(start_idx, len(fields)):
            fname = fields[k]["semanticName"]
            abschn_text = abschnitte.get(fname, "")
            frage_text = fragen.get(fname, "")

            if abschn_text and (kombi_re.search(abschn_text) or token_re.search(abschn_text)):
                return k
            if kombi_re.search(fname) or token_re.search(fname):
                return k
            if ziel_typ in ("frage", "punkt", "nr", "nummer", "ziffer") and (
                kombi_re.search(frage_text) or token_re.search(frage_text)
            ):
                return k
        return None

    @staticmethod
    def _parent_subform(fname: str) -> str:
        teile = re.split(r"(?<!\\)\.", fname)
        if len(teile) < 4:
            return ""
        letzter_ordner = teile[-2].lower()
        if any(letzter_ordner.startswith(p) for p in ("page", "seite", "#subform", "#area")):
            return ""
        return ".".join(teile[:-1])

    @classmethod
    def ergaenze_untergeordnete_skip_regeln(cls, fields: list, cb_gruppen: list, ki_daten: dict) -> None:
        """Erstellt Überspringregeln für einzelne Checkboxen, denen eingerückte Detailfelder direkt untergeordnet sind."""
        gruppierte_ids = {opt["id"] for grp in (cb_gruppen or []) for opt in grp.get("optionen", [])}
        abschnitte = ki_daten.get("abschnitte", {})
        skip_regeln = ki_daten.setdefault("skip_regeln", [])

        cb_pro_subform: dict[str, int] = {}
        for f in fields:
            if f.get("type") == "CheckBox" and f["semanticName"] not in gruppierte_ids:
                sub = cls._parent_subform(f["semanticName"])
                if sub:
                    cb_pro_subform[sub] = cb_pro_subform.get(sub, 0) + 1

        for i, f in enumerate(fields):
            fn = f["semanticName"]
            if f.get("type") != "CheckBox" or fn in gruppierte_ids or "x0" not in f:
                continue

            cb_sub = cls._parent_subform(fn)
            eigener_container = (
                bool(cb_sub)
                and cb_pro_subform.get(cb_sub, 0) == 1
                and (i == 0 or cls._parent_subform(fields[i - 1]["semanticName"]) != cb_sub)
            )
            cb_x0, cb_page = f.get("x0", 0), f.get("page", 1)
            prev_y = f.get("y0", 0)
            unterfelder = []

            for k in range(i + 1, len(fields)):
                kand = fields[k]
                kfn = kand["semanticName"]
                if kand.get("page", 1) != cb_page or kfn in abschnitte:
                    break
                kx0, ky0 = kand.get("x0", 0), kand.get("y0", 0)
                ist_auswahl = kand.get("type") in ("CheckBox", "RadioButton")
                if ist_auswahl and kx0 <= cb_x0 + 8.0:
                    break

                gleicher_container = eigener_container and cls._parent_subform(kfn) == cb_sub
                if eigener_container and not gleicher_container:
                    stamm = re.sub(r"\[\d+\]$", "", re.split(r"(?<!\\)\.", fn)[-1]).lower()[:10]
                    if len(stamm) < 5 or stamm not in kfn.lower():
                        break

                min_einrueckung = cb_x0 + (80.0 if ist_auswahl else 10.0)
                if gleicher_container or (kx0 >= min_einrueckung and (ky0 - prev_y) <= 36.0):
                    unterfelder.append(kfn)
                    prev_y = max(prev_y, ky0)
                else:
                    break

            if unterfelder:
                skip_regeln.append({"wenn_feld": fn, "wert": "Nein", "ueberspringe": unterfelder})

    @staticmethod
    def dedupliziere_regeln(regeln: list[dict]) -> list[dict]:
        eindeutig: list[dict] = []
        gesehen: set[tuple] = set()
        for r in regeln:
            key = (r.get("wenn_feld"), r.get("wert"), r.get("radio_value"), tuple(r.get("ueberspringe", [])))
            if key not in gesehen:
                gesehen.add(key)
                eindeutig.append(r)
        return eindeutig
