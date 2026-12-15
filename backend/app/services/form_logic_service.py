from app.utils.choice_group_handler import ChoiceGroupHandler
from app.utils.field_validator import FieldValidator
from app.utils.form_structure_builder import FormStructureBuilder
from app.utils.skip_rule_engine import SkipRuleEngine
from app.utils.table_block_handler import TableBlockHandler


class FormLogicService:
    """Steuert den Ablauf von Fragen und Antworten und bindet Validierung, Auswahlfelder sowie Sprungregeln ein."""

    validiere_eingabe = FieldValidator.validiere_eingabe
    bereite_struktur_vor = FormStructureBuilder.bereite_struktur_vor
    loese_fokus_feld_auf = FormStructureBuilder.loese_fokus_feld_auf
    loese_gruppen_felder_auf = FormStructureBuilder.loese_gruppen_felder_auf
    aktualisiere_block_antwort = TableBlockHandler.aktualisiere_block_antwort
    aktualisiere_checkbox_gruppe = ChoiceGroupHandler.aktualisiere_gruppe

    @classmethod
    def verarbeite_eingabe(cls, session: dict, user_text: str) -> None:
        """Verarbeitet die aktuelle Nutzereingabe für Tabellenabfragen, Auswahlgruppen oder einzelne Formularfelder."""
        sprache = session.get("sprache", "Deutsch")
        ist_skip = user_text == " "

        if session.get("offene_block_frage"):
            cls._verarbeite_block_antwort(session, user_text, ist_skip, sprache)
            return

        if session.get("offene_cb_gruppe") is not None:
            g_idx = session["offene_cb_gruppe"]
            grp = session["checkbox_gruppen"][g_idx]
            if ist_skip:
                session.pop("offene_cb_gruppe", None)
                ChoiceGroupHandler.wende_auswahl_an(session, grp, set())
                return

            tokens = ChoiceGroupHandler.parse_auswahl_tokens(grp, user_text)
            if not tokens:
                session["validierungs_fehler"] = FieldValidator.auswahl_fehler(sprache)
                return

            session.pop("offene_cb_gruppe", None)
            ChoiceGroupHandler.wende_auswahl_an(session, grp, tokens)
            return

        fehlende = [f for f in session["fields"] if f["value"] is None]
        if not fehlende:
            return

        aktuelles_feld = fehlende[0]
        if ist_skip:
            aktuelles_feld["value"] = ""
            if aktuelles_feld.get("type") == "CheckBox":
                SkipRuleEngine.ueberspringe_folgefelder(session, aktuelles_feld["semanticName"], False)
            return

        fehler, bereinigter_wert = FieldValidator.validiere_eingabe(session, aktuelles_feld, user_text.strip())
        if fehler:
            session["validierungs_fehler"] = fehler
            return
        cls.setze_feldwert_und_autoskip(session, aktuelles_feld, bereinigter_wert)

    @staticmethod
    def _verarbeite_block_antwort(session: dict, user_text: str, ist_skip: bool, sprache: str) -> None:
        if not ist_skip and not FieldValidator.ist_ja(user_text) and not FieldValidator.ist_nein(user_text):
            session["validierungs_fehler"] = FieldValidator.ja_nein_fehler(sprache)
            return

        pending = session.pop("offene_block_frage")
        block = session["wiederholungs_bloecke"][pending["block_idx"]]
        e_idx = pending["eintrag_idx"]

        if not ist_skip and FieldValidator.ist_ja(user_text):
            if e_idx not in block["freigeschaltet"]:
                block["freigeschaltet"].append(e_idx)
        else:
            skip_set = {n for gruppe in block["eintraege"][e_idx:] for n in gruppe}
            for f in session["fields"]:
                if f["semanticName"] in skip_set and f["value"] is None:
                    f["value"] = ""

    @classmethod
    def setze_feldwert_und_autoskip(
        cls, session: dict, feld: dict, clean_text: str, ist_bearbeitung: bool = False
    ) -> None:
        """Speichert einen geprüften Feldwert und wendet abhängige Überspring- sowie Ausschlussregeln an."""
        if feld["type"] == "CheckBox":
            war_ja = feld.get("value") == "Yes"
            ist_ja = FieldValidator.ist_ja(clean_text)
            feld["value"] = "Yes" if ist_ja else "Off"
            fname = feld["semanticName"]

            if ist_bearbeitung and war_ja != ist_ja:
                SkipRuleEngine.oeffne_folgefelder(session, fname, war_ja)

            SkipRuleEngine.ueberspringe_folgefelder(session, fname, ist_ja, ueberschreibe_wert=ist_bearbeitung)
            if ist_ja:
                SkipRuleEngine.wende_ausschluss_an(session, fname)
        else:
            _, norm_text = FieldValidator.validiere_eingabe(session, feld, clean_text)
            feld["value"] = norm_text

    @classmethod
    def ermittle_naechste_frage(cls, session: dict) -> dict:
        """Bestimmt das nächste offene Element und stellt Fragetext, Auswahloptionen sowie Fokusfeld bereit."""
        fehlende = [f for f in session["fields"] if f["value"] is None]
        if not fehlende:
            session["is_complete"] = True
            session["offene_block_frage"] = None
            session["offene_cb_gruppe"] = None
            return {
                "reply": session["ki_abschluss"],
                "pdf_fokus_feld": None,
                "chat_field_id": None,
                "options": None,
                "multi_select": False
            }

        aktuelles_feld = fehlende[0]
        naechstes_feld = aktuelles_feld["semanticName"]
        sprache = session.get("sprache", "Deutsch")
        val_fehler = session.pop("validierungs_fehler", None)

        abschnitts_info = (
            None if (val_fehler or ChoiceGroupHandler.ist_virtuelles_folgefeld(session, naechstes_feld))
            else session.get("ki_abschnitte", {}).get(naechstes_feld)
        )

        for b_idx, block in enumerate(session.get("wiederholungs_bloecke", [])):
            for e_idx, gruppe in enumerate(block["eintraege"]):
                if naechstes_feld not in gruppe:
                    continue
                if e_idx not in block["freigeschaltet"]:
                    session["offene_block_frage"] = {"block_idx": b_idx, "eintrag_idx": e_idx}
                    session["offene_cb_gruppe"] = None
                    frage = block["startfrage"] if (e_idx == 0 and block.get("startfrage")) else block["zwischenfrage"]
                    return cls._baue_schritt(
                        frage=frage,
                        voranstellen=val_fehler or (abschnitts_info if e_idx == 0 else None),
                        fokus=naechstes_feld,
                        field_id=f"__BLOCK_{b_idx}_{e_idx}__",
                        options=FieldValidator.ja_nein_optionen(sprache),
                    )
                if e_idx == 0 and block.get("startfrage"):
                    abschnitts_info = None

        session["offene_block_frage"] = None

        g_idx, cb_grp = ChoiceGroupHandler.finde_gruppe_fuer_feld(session, naechstes_feld)
        if cb_grp:
            session["offene_cb_gruppe"] = g_idx
            return cls._baue_schritt(
                frage=cb_grp["frage"],
                voranstellen=val_fehler or abschnitts_info,
                fokus=ChoiceGroupHandler.gruppen_feld_ids(cb_grp),
                field_id=f"__CBGROUP_{g_idx}__",
                options=[{"id": opt.get("value") or opt["id"], "label": opt["label"]} for opt in cb_grp["optionen"]],
                multi_select=cb_grp.get("mehrfachauswahl", False),
            )

        session["offene_cb_gruppe"] = None
        frage = session["ki_fragen"].get(naechstes_feld, f"Bitte geben Sie '{naechstes_feld}' an:")
        ist_einzel_cb = aktuelles_feld.get("type") == "CheckBox"
        return cls._baue_schritt(
            frage=frage,
            voranstellen=val_fehler or abschnitts_info,
            fokus=naechstes_feld,
            field_id=naechstes_feld,
            options=FieldValidator.ja_nein_optionen(sprache) if ist_einzel_cb else None,
        )

    @staticmethod
    def _baue_schritt(
        frage: str,
        voranstellen: str | None,
        fokus: str | list[str],
        field_id: str,
        options: list[dict] | None = None,
        multi_select: bool = False,
    ) -> dict:
        reply = f"{voranstellen}\n\n---\n{frage}" if voranstellen else frage
        return {
            "reply": reply,
            "pdf_fokus_feld": fokus,
            "chat_field_id": field_id,
            "options": options,
            "multi_select": multi_select,
        }
