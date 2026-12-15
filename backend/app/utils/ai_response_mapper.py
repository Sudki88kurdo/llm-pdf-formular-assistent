import json
import re


class AiResponseMapper:
    """Liest das JSON der KI-Analyse ein und ordnet numerische IDs den PDF-Feldnamen zu."""

    _EMOJI_PREFIX_RE = re.compile(r"^[\U0001F300-\U0001FAFF\u2600-\u27BF\s]+")

    UNTERLAGEN_MUSTER = re.compile(
        r"(?<!^)(?<!\*)[ \t]*\n?[ \t]*(\*\*)?("
        r"(?:Benötigte|Erforderliche|Notwendige)\s+(?:Unterlagen|Nachweise|Belege)"
        r"|(?:المستندات|الوثائق|الأوراق)\s+(?:المطلوبة|اللازمة)"
        r"|(?:Gerekli|İstenen)\s+(?:Belgeler|Evraklar)"
        r"|(?:Required|Needed)\s+(?:Documents|Attachments)"
        r")",
        re.IGNORECASE,
    )

    @classmethod
    def formatiere_einleitung(cls, text: str) -> str:
        """Stellt sicher, dass vor dem Hinweis auf benötigte Unterlagen immer eine Leerzeile steht."""
        clean = (text or "").strip()
        if not clean:
            return ""
        clean = cls.UNTERLAGEN_MUSTER.sub(lambda m: f"\n\n{m.group(1) or ''}{m.group(2)}", clean)
        clean = re.sub(r"(?<!\n)\n(?!\n)(?=\*\*[^*\n]{2,60}:\*\*)", "\n\n", clean)
        return re.sub(r"\n{3,}", "\n\n", clean)

    @staticmethod
    def sicheres_json_laden(raw_text: str) -> dict:
        """Entfernt optionale Markdown-Begrenzungen aus der Modellantwort und lädt das JSON-Objekt."""
        text = raw_text.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                return json.loads(text[start:end + 1])
            raise

    @staticmethod
    def loese_feldname_auf(key, index_map: dict, erlaubte_namen: set) -> str | None:
        k_str = str(key).strip()
        if k_str in index_map:
            return index_map[k_str]
        if k_str in erlaubte_namen:
            return k_str
        return None

    @classmethod
    def mappe_ki_antwort(
        cls, raw_text: str, extracted_fields: list, index_map: dict, sprache: str = "Deutsch"
    ) -> dict:
        """Verarbeitet die vollständige Modellantwort und ordnet alle Verweise den PDF-Feldnamen zu."""
        roh_daten = cls.sicheres_json_laden(raw_text)
        erlaubte_namen = set(index_map.values())

        checkbox_gruppen, einzel_cb_fragen = cls._mappe_checkbox_gruppen(
            roh_daten.get("checkbox_gruppen", []), index_map, erlaubte_namen, sprache
        )
        wiederholungs_bloecke = cls._mappe_bloecke(
            roh_daten.get("wiederholungs_bloecke", []), index_map, erlaubte_namen
        )
        unterschrift_auswahl = cls._mappe_unterschrift_auswahl(
            roh_daten.get("unterschrift_auswahl"), index_map, erlaubte_namen
        )
        behoerden_felder = cls._mappe_id_liste(roh_daten.get("behoerden_felder", []), index_map, erlaubte_namen)
        ausschluss_logik = [
            [opt["id"] for opt in grp["optionen"]]
            for grp in checkbox_gruppen
            if not grp.get("mehrfachauswahl", False) and len(grp["optionen"]) >= 2
        ]
        fragen, fehlende_uebersetzungen = cls._mappe_fragen(
            roh_daten.get("fragen", {}),
            extracted_fields,
            index_map,
            erlaubte_namen,
            checkbox_gruppen,
            unterschrift_auswahl,
            sprache,
            einzel_cb_fragen=einzel_cb_fragen,
            wiederholungs_bloecke=wiederholungs_bloecke,
            behoerden_felder=behoerden_felder,
        )

        return {
            "einleitung": cls.formatiere_einleitung(roh_daten.get("einleitung", "")),
            "abschnitte": cls._mappe_abschnitte(roh_daten.get("abschnitte", {}), index_map, erlaubte_namen),
            "fragen": fragen,
            "abschluss": roh_daten.get("abschluss", "Alle Fragen sind beantwortet. Bitte lade das PDF herunter."),
            "checkbox_gruppen": checkbox_gruppen,
            "ausschluss_logik": ausschluss_logik,
            "skip_regeln": cls._mappe_skip_regeln(roh_daten.get("skip_regeln", []), index_map, erlaubte_namen),
            "wiederholungs_bloecke": wiederholungs_bloecke,
            "pflichtfelder": cls._mappe_id_liste(roh_daten.get("pflichtfelder", []), index_map, erlaubte_namen),
            "behoerden_felder": behoerden_felder,
            "unterschrift_auswahl": unterschrift_auswahl,
            "_fehlende_uebersetzungen": fehlende_uebersetzungen,
        }

    @classmethod
    def _mappe_checkbox_gruppen(
        cls, rohe_gruppen: list, index_map: dict, erlaubte_namen: set, sprache: str = "Deutsch"
    ) -> tuple[list[dict], dict[str, str]]:
        """Überträgt Gruppenkennungen und überführt einzelne Checkboxen in reguläre Einzelfragen."""
        gruppen_mapped = []
        einzel_cb_fragen: dict[str, str] = {}
        for grp in rohe_gruppen:
            optionen = []
            gesehen = set()
            for opt in grp.get("optionen", []):
                echter_name = cls.loese_feldname_auf(opt.get("id"), index_map, erlaubte_namen)
                label = str(opt.get("label", "")).strip()
                val = str(opt.get("value", "")).strip()
                schluessel = f"{echter_name}::{val}"
                if echter_name and label and schluessel not in gesehen:
                    eintrag = {"id": echter_name, "label": label}
                    if val:
                        eintrag["value"] = val
                    optionen.append(eintrag)
                    gesehen.add(schluessel)

            if len(optionen) >= 2:
                gruppen_mapped.append({
                    "frage": grp.get("frage", "").strip(),
                    "mehrfachauswahl": bool(grp.get("mehrfachauswahl", False)),
                    "optionen": optionen
                })
            elif len(optionen) == 1:
                g_frage = str(grp.get("frage", "")).strip()
                opt_label = optionen[0]["label"]
                tpl = cls.CHECKBOX_FALLBACK.get(sprache, cls.CHECKBOX_FALLBACK["Deutsch"])
                einzel_cb_fragen[optionen[0]["id"]] = g_frage or (
                    opt_label if opt_label.endswith(("?", "؟")) else tpl.format(label=opt_label)
                )
        return gruppen_mapped, einzel_cb_fragen

    @classmethod
    def _mappe_abschnitte(cls, rohe_abschnitte: dict, index_map: dict, erlaubte_namen: set) -> dict:
        abschnitte_mapped = {}
        for k, info_text in rohe_abschnitte.items():
            echter_name = cls.loese_feldname_auf(k, index_map, erlaubte_namen)
            if echter_name and info_text:
                clean_info = cls._EMOJI_PREFIX_RE.sub("", str(info_text)).strip()
                if clean_info:
                    abschnitte_mapped[echter_name] = clean_info
        return abschnitte_mapped

    DATUM_FALLBACK = {
        "Deutsch": "Welches Datum soll hier eingetragen werden (TT.MM.JJJJ)?",
        "Arabisch": "ما هو التاريخ الذي يجب إدخاله هنا (TT.MM.JJJJ)؟",
        "Türkisch": "Buraya hangi tarih yazılmalıdır (GG.AA.YYYY)?",
        "Englisch": "What date should be entered here (DD.MM.YYYY)?",
    }

    SIGNATUR_DATUM_FALLBACK = {
        "Deutsch": "Welches Datum soll bei der Unterschrift ({rolle}) eingetragen werden (TT.MM.JJJJ)?",
        "Arabisch": "ما هو تاريخ التوقيع ({rolle}) بصيغة TT.MM.JJJJ؟",
        "Türkisch": "İmza tarihi nedir ({rolle}, GG.AA.YYYY)?",
        "Englisch": "What is the signature date ({rolle}, DD.MM.YYYY)?",
    }

    TEXT_FALLBACK = {
        "Deutsch": "Bitte geben Sie folgende Angabe ein: {label}",
        "Arabisch": "يرجى إدخال المعلومة التالية: {label}",
        "Türkisch": "Lütfen şu bilgiyi girin: {label}",
        "Englisch": "Please enter the following information: {label}",
    }

    CHECKBOX_FALLBACK = {
        "Deutsch": "Trifft Folgendes zu: {label}?",
        "Arabisch": "هل ينطبق التالي: {label}؟",
        "Türkisch": "Şu durum geçerli mi: {label}?",
        "Englisch": "Does the following apply: {label}?",
    }

    @staticmethod
    def bereinige_feldname(fname: str) -> str:
        """Kürzt technische XFA-Pfade auf einen lesbaren Feldnamen."""
        teil = re.split(r"(?<!\\)\.", fname)[-1].replace("\\.", ".")
        teil = re.sub(r"\[\d+\]", "", teil)
        return re.sub(r"[_\-]+", " ", teil).strip() or fname

    @classmethod
    def _mappe_fragen(
        cls,
        rohe_fragen: dict,
        extracted_fields: list,
        index_map: dict,
        erlaubte_namen: set,
        checkbox_gruppen: list[dict] | None = None,
        unterschrift_auswahl: dict | None = None,
        sprache: str = "Deutsch",
        einzel_cb_fragen: dict[str, str] | None = None,
        wiederholungs_bloecke: list[dict] | None = None,
        behoerden_felder: list[str] | None = None,
    ) -> tuple[dict, list[tuple[str, str, str]]]:
        """Weist jedem Formularfeld eine Frage zu und erfasst fehlende Übersetzungen für weitere Sprachen."""
        fragen_mapped = dict(einzel_cb_fragen or {})
        for k, frage_text in rohe_fragen.items():
            echter_name = cls.loese_feldname_auf(k, index_map, erlaubte_namen)
            if echter_name and frage_text:
                fragen_mapped[echter_name] = frage_text

        gruppen_fallback = {}
        gruppen_ids = set()
        for grp in (checkbox_gruppen or []):
            g_frage = grp.get("frage", "").rstrip("?؟").strip()
            for opt in grp.get("optionen", []):
                gruppen_ids.add(opt["id"])
                if g_frage and opt.get("label"):
                    gruppen_fallback[opt["id"]] = f"{g_frage}: {opt['label']}?"

        folgezeilen_ids = {
            fn for b in (wiederholungs_bloecke or []) for zeile in b.get("eintraege", [])[1:] for fn in zeile
        }
        behoerden_set = set(behoerden_felder or [])

        signatur_rollen = {}
        if isinstance(unterschrift_auswahl, dict):
            for opt in unterschrift_auswahl.get("optionen", []):
                for fn in opt.get("felder", []):
                    signatur_rollen[fn] = opt.get("label", "")

        fehlende_uebersetzungen: list[tuple[str, str, str]] = []
        for f in extracted_fields:
            fname = f["semanticName"]
            if fname in fragen_mapped:
                continue
            if fname in gruppen_fallback:
                fragen_mapped[fname] = gruppen_fallback[fname]
                continue
            if fname in signatur_rollen and signatur_rollen[fname]:
                tpl = cls.SIGNATUR_DATUM_FALLBACK.get(sprache, cls.SIGNATUR_DATUM_FALLBACK["Deutsch"])
                fragen_mapped[fname] = tpl.format(rolle=signatur_rollen[fname])
                continue
            if any(w in fname.lower() for w in ("datum", "date")):
                fragen_mapped[fname] = cls.DATUM_FALLBACK.get(sprache, cls.DATUM_FALLBACK["Deutsch"])
                continue

            lesbar = (f.get("pdf_label") or cls.bereinige_feldname(fname)).strip()
            ftyp = f.get("type", "Text")
            if ftyp in ("CheckBox", "RadioButton"):
                tpl = cls.CHECKBOX_FALLBACK.get(sprache, cls.CHECKBOX_FALLBACK["Deutsch"])
                fragen_mapped[fname] = lesbar if lesbar.endswith(("?", "؟")) else tpl.format(label=lesbar)
            else:
                tpl = cls.TEXT_FALLBACK.get(sprache, cls.TEXT_FALLBACK["Deutsch"])
                fragen_mapped[fname] = tpl.format(label=lesbar)

            if (
                sprache != "Deutsch"
                and ftyp != "RadioButton"
                and fname not in gruppen_ids
                and fname not in folgezeilen_ids
                and fname not in behoerden_set
            ):
                fehlende_uebersetzungen.append((fname, ftyp, lesbar))

        return fragen_mapped, fehlende_uebersetzungen

    @classmethod
    def _mappe_id_liste(cls, id_liste: list, index_map: dict, erlaubte_namen: set) -> list[str]:
        mapped = [cls.loese_feldname_auf(k, index_map, erlaubte_namen) for k in id_liste]
        return [n for n in mapped if n]

    @classmethod
    def _mappe_skip_regeln(cls, rohe_regeln: list, index_map: dict, erlaubte_namen: set) -> list[dict]:
        skip_mapped = []
        for regel in rohe_regeln:
            trigger = cls.loese_feldname_auf(regel.get("wenn_feld"), index_map, erlaubte_namen)
            wert = str(regel.get("wert", "Ja")).strip().capitalize()
            ziele = cls._mappe_id_liste(regel.get("ueberspringe", []), index_map, erlaubte_namen)
            if trigger and ziele:
                skip_mapped.append({
                    "wenn_feld": trigger,
                    "wert": "Ja" if wert in ("Ja", "Yes", "True", "1") else "Nein",
                    "ueberspringe": ziele
                })
        return skip_mapped

    @classmethod
    def _mappe_bloecke(cls, rohe_bloecke: list, index_map: dict, erlaubte_namen: set) -> list[dict]:
        bloecke_mapped = []
        for block in rohe_bloecke:
            eintraege_mapped = []
            for zeile in block.get("eintraege", []):
                mapped_zeile = cls._mappe_id_liste(zeile, index_map, erlaubte_namen)
                if mapped_zeile:
                    eintraege_mapped.append(mapped_zeile)

            if len(eintraege_mapped) >= 2:
                bloecke_mapped.append({
                    "startfrage": block.get("startfrage", ""),
                    "zwischenfrage": block.get("zwischenfrage", ""),
                    "eintraege": eintraege_mapped
                })
        return bloecke_mapped

    @classmethod
    def _mappe_unterschrift_auswahl(cls, roh: dict | None, index_map: dict, erlaubte_namen: set) -> dict | None:
        if not isinstance(roh, dict):
            return None
        optionen = [
            {"label": str(o.get("label", "")).strip(), "felder": cls._mappe_id_liste(o.get("felder", []), index_map, erlaubte_namen)}
            for o in roh.get("optionen", []) if isinstance(o, dict)
        ]
        optionen = [o for o in optionen if o["label"] and o["felder"]]
        return {"frage": str(roh.get("frage", "")).strip(), "optionen": optionen} if len(optionen) >= 2 else None
