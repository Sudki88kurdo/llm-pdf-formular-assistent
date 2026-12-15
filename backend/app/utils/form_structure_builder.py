from app.utils.choice_group_builder import ChoiceGroupBuilder
from app.utils.choice_group_handler import ChoiceGroupHandler
from app.utils.jump_rule_extractor import JumpRuleExtractor
from app.utils.table_block_handler import TableBlockHandler


class FormStructureBuilder:
    """Bereitet extrahierte PDF-Felder strukturell auf, filtert Behördenfelder und ergänzt Pflichtmarkierungen."""

    PFLICHTFELD_LABEL = "*"

    ANTRAGSTELLER_NUMMERN = (
        "kg-nr", "kindergeld", "bg-nr", "bgnummer", "kundennummer", "matrikel", "aktenzeichen", "telefon"
    )

    FAMILIENSTAND_SEIT_FRAGE = {
        "Deutsch": "Seit wann besteht dieser Familienstand (Datum im Format TT.MM.JJJJ)?",
        "Arabisch": "منذ متى وهذه الحالة الاجتماعية قائمة (التاريخ بصيغة TT.MM.JJJJ)؟",
        "Türkisch": "Bu medeni hal ne zamandan beri geçerli (GG.AA.YYYY biçiminde tarih)?",
        "Englisch": "Since when has this marital status applied (date in DD.MM.YYYY format)?"
    }

    @classmethod
    def bereite_struktur_vor(cls, fields: list, ki_daten: dict, sprache: str) -> tuple[list, list, list]:
        behoerden_set = set(ki_daten.get("behoerden_felder", []))
        pflicht_set = set(ki_daten.get("pflichtfelder", []))
        fragen_dict = ki_daten.get("fragen", {})
        pflicht_label = cls.PFLICHTFELD_LABEL

        gefilterte_felder = cls._filtere_und_markiere_felder(
            fields, behoerden_set, pflicht_set, fragen_dict, sprache, pflicht_label
        )

        gefilterte_felder, cb_gruppen = ChoiceGroupBuilder.initialisiere_gruppen(
            gefilterte_felder,
            ki_daten.get("checkbox_gruppen", []),
            fragen_dict,
            pflicht_set,
            pflicht_label,
            ki_daten.get("unterschrift_auswahl")
        )

        gefilterte_felder, bloecke = TableBlockHandler.initialisiere_bloecke(
            gefilterte_felder, ki_daten.get("wiederholungs_bloecke", []), sprache, fragen_dict
        )

        JumpRuleExtractor.ergaenze_aus_labels(gefilterte_felder, ki_daten)
        JumpRuleExtractor.ergaenze_untergeordnete_skip_regeln(gefilterte_felder, cb_gruppen, ki_daten)
        ki_daten["skip_regeln"] = JumpRuleExtractor.dedupliziere_regeln(ki_daten.get("skip_regeln", []))

        return gefilterte_felder, bloecke, cb_gruppen

    @classmethod
    def _filtere_und_markiere_felder(
        cls,
        fields: list,
        behoerden_set: set,
        pflicht_set: set,
        fragen_dict: dict,
        sprache: str,
        pflicht_label: str
    ) -> list:
        """Schließt interne Behördenfelder aus, vereinheitlicht Datumsfragen zum Familienstand und setzt Pflichtsterne."""
        gefiltert = []
        for f in fields:
            fname = f["semanticName"]
            fname_lower = fname.lower()
            ist_antragsteller_nr = any(w in fname_lower for w in cls.ANTRAGSTELLER_NUMMERN)
            if (fname in behoerden_set and not ist_antragsteller_nr) or any(
                w in fname_lower for w in ["bearbeitungsvermerk", "behörde", "behoerde", "eingangsstempel", "pruefvermerk"]
            ):
                continue

            frage_text = fragen_dict.get(fname, "")
            if f.get("type") not in ("CheckBox", "RadioButton") and (
                ("seit" in fname_lower and "seite" not in fname_lower)
                or (
                    any(w in frage_text.lower() for w in ["seit wann", "منذ متى", "ne zamandan", "since when"])
                    and any(w in frage_text.lower() for w in ["ledig", "أعزب", "عزباء", "bekar", "single"])
                )
            ):
                fragen_dict[fname] = cls.FAMILIENSTAND_SEIT_FRAGE.get(
                    sprache, cls.FAMILIENSTAND_SEIT_FRAGE["Deutsch"]
                )

            ist_pflicht = fname in pflicht_set
            f["required"] = ist_pflicht
            if ist_pflicht and fname in fragen_dict and "*" not in fragen_dict[fname]:
                fragen_dict[fname] = f"{fragen_dict[fname].rstrip()} {pflicht_label}"

            gefiltert.append(f)
        return gefiltert

    @staticmethod
    def loese_fokus_feld_auf(session: dict, field_id: str | None) -> str | None:
        if not field_id:
            return None
        try:
            if field_id.startswith("__BLOCK_"):
                return TableBlockHandler.loese_block_feld_auf(session, field_id)
            if field_id.startswith("__CBGROUP_"):
                g_idx = int(field_id.strip("_").split("_")[1])
                return session["checkbox_gruppen"][g_idx]["optionen"][0]["id"]
        except (IndexError, ValueError, KeyError):
            return None
        return field_id

    @classmethod
    def loese_gruppen_felder_auf(cls, session: dict, field_id: str | None) -> list[str]:
        if not field_id:
            return []
        try:
            if field_id.startswith("__CBGROUP_"):
                g_idx = int(field_id.strip("_").split("_")[1])
                return ChoiceGroupHandler.gruppen_feld_ids(session["checkbox_gruppen"][g_idx])
            if field_id.startswith("__BLOCK_"):
                erstes = cls.loese_fokus_feld_auf(session, field_id)
                return [erstes] if erstes else []
        except (IndexError, ValueError, KeyError):
            return []
        return [field_id]
