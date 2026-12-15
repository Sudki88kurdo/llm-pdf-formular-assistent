from app.utils.field_validator import FieldValidator
from app.utils.skip_rule_engine import SkipRuleEngine


class ChoiceGroupHandler:
    """Verarbeitet Nutzerauswahlen für Checkbox- und RadioButton-Gruppen einschließlich nachträglicher Änderungen."""

    @staticmethod
    def gruppen_feld_ids(grp: dict) -> list[str]:
        return list(dict.fromkeys(fn for opt in grp.get("optionen", []) for fn in opt.get("felder", [opt["id"]])))

    @classmethod
    def finde_gruppe_fuer_feld(cls, session: dict, feld_name: str) -> tuple[int, dict | None]:
        for g_idx, grp in enumerate(session.get("checkbox_gruppen", [])):
            if grp.get("is_virtual"):
                if grp.get("ausgewaehlt") is None and feld_name in cls.gruppen_feld_ids(grp):
                    return g_idx, grp
            elif any(opt["id"] == feld_name for opt in grp["optionen"]):
                return g_idx, grp
        return -1, None

    @classmethod
    def ist_virtuelles_folgefeld(cls, session: dict, feld_name: str) -> bool:
        return any(
            grp.get("is_virtual") and grp.get("ausgewaehlt") is not None and feld_name in cls.gruppen_feld_ids(grp)
            for grp in session.get("checkbox_gruppen", [])
        )

    @staticmethod
    def parse_auswahl_tokens(grp: dict, raw_text: str) -> set[str]:
        """Löst gültige Optionskennungen aus strukturierten Auswahlwerten oder Texteingaben heraus."""
        clean = raw_text.strip()
        if not clean:
            return set()

        erlaubt = {opt.get("value") or opt["id"] for opt in grp.get("optionen", [])}
        if clean.startswith("__CBSELECT__:"):
            raw_payload = clean.split(":", 1)[1].split("||", 1)[0]
            return {t.strip() for t in raw_payload.split(",") if t.strip() in erlaubt}

        teile = [t.strip().lower() for t in (clean.split(",") if grp.get("mehrfachauswahl") else [clean]) if t.strip()]
        treffer = set()
        for teil in teile:
            for opt in grp.get("optionen", []):
                token = opt.get("value") or opt["id"]
                label_low = opt.get("label", "").strip().lower()
                if (
                    teil == label_low
                    or teil == token.lower()
                    or (FieldValidator.ist_ja(teil) and FieldValidator.ist_ja(label_low))
                    or (FieldValidator.ist_nein(teil) and FieldValidator.ist_nein(label_low))
                ):
                    treffer.add(token)
        return treffer

    @classmethod
    def wende_auswahl_an(cls, session: dict, grp: dict, ausgewaehlte_tokens: set[str]) -> None:
        """Speichert die Gruppenauswahl und aktualisiert abhängige Folgefelder."""
        if grp.get("is_virtual"):
            cls._wende_virtuelle_auswahl_an(session, grp, ausgewaehlte_tokens, ueberschreibe=False)
            return

        feld_map = {f["semanticName"]: f for f in session["fields"]}

        if grp.get("is_radio"):
            feld_id = grp["optionen"][0]["id"]
            gewaehlter_wert, gewaehltes_label = cls._finde_radio_auswahl(grp, ausgewaehlte_tokens)
            if feld_id in feld_map:
                feld_map[feld_id]["value"] = gewaehlter_wert or "Off"

            ist_ja = FieldValidator.ist_ja(gewaehltes_label) if gewaehltes_label else False
            SkipRuleEngine.ueberspringe_folgefelder(session, feld_id, ist_ja)
            return

        gepaarte_map = grp.get("gepaarte_felder", {})
        for opt in grp["optionen"]:
            cid = opt["id"]
            ist_gewaehlt = cid in ausgewaehlte_tokens
            if cid in feld_map:
                feld_map[cid]["value"] = "Yes" if ist_gewaehlt else "Off"

            if not ist_gewaehlt and cid in gepaarte_map:
                for ziel_feld in gepaarte_map[cid]:
                    ziel = feld_map.get(ziel_feld)
                    if ziel and ziel["value"] is None:
                        ziel["value"] = ""

            if ist_gewaehlt or not grp.get("mehrfachauswahl", True):
                SkipRuleEngine.ueberspringe_folgefelder(session, cid, ist_gewaehlt)

        cls._aktualisiere_gruppen_seit_feld(session, grp, ausgewaehlte_tokens, ueberschreibe_wert=False)

    @classmethod
    def aktualisiere_gruppe(cls, session: dict, group_field_id: str, raw_value: str) -> list[str]:
        """Übernimmt eine nachträgliche Korrektur an einer Auswahlgruppe und passt abhängige Felder an."""
        g_idx = int(group_field_id.strip("_").split("_")[1])
        grp = session["checkbox_gruppen"][g_idx]
        neue_tokens = cls.parse_auswahl_tokens(grp, raw_value)
        feld_map = {f["semanticName"]: f for f in session["fields"]}

        if grp.get("is_virtual"):
            return cls._wende_virtuelle_auswahl_an(session, grp, neue_tokens, ueberschreibe=True)

        if grp.get("is_radio"):
            feld_id = grp["optionen"][0]["id"]
            feld = feld_map.get(feld_id)
            alt_wert = str(feld["value"] or "") if feld else ""
            alt_opt = next((o for o in grp["optionen"] if (o.get("value") or o["id"]) == alt_wert), None)

            neu_wert, neu_label = cls._finde_radio_auswahl(grp, neue_tokens)
            if feld:
                feld["value"] = neu_wert if neu_wert else "Off"

            alt_ja = FieldValidator.ist_ja(alt_opt["label"]) if alt_opt else False
            neu_ja = FieldValidator.ist_ja(neu_label) if neu_label else False
            if alt_ja != neu_ja:
                SkipRuleEngine.oeffne_folgefelder(session, feld_id, alt_ja)
                SkipRuleEngine.ueberspringe_folgefelder(session, feld_id, neu_ja, ueberschreibe_wert=True)
            return [feld_id]

        gepaarte_map = grp.get("gepaarte_felder", {})
        aenderungen = []
        for opt in grp["optionen"]:
            cid = opt["id"]
            feld = feld_map.get(cid)
            war_gewaehlt = (feld["value"] == "Yes") if feld else False
            ist_gewaehlt = cid in neue_tokens
            if feld:
                feld["value"] = "Yes" if ist_gewaehlt else "Off"
            if war_gewaehlt != ist_gewaehlt:
                aenderungen.append((cid, war_gewaehlt, ist_gewaehlt))

        for cid, war_gewaehlt, ist_gewaehlt in aenderungen:
            if ist_gewaehlt and cid in gepaarte_map:
                for ziel in gepaarte_map[cid]:
                    zf = feld_map.get(ziel)
                    if zf and zf["value"] == "":
                        zf["value"] = None
            SkipRuleEngine.oeffne_folgefelder(session, cid, war_gewaehlt)

        for opt in grp["optionen"]:
            cid = opt["id"]
            ist_gewaehlt = cid in neue_tokens
            if not ist_gewaehlt and cid in gepaarte_map:
                for ziel in gepaarte_map[cid]:
                    zf = feld_map.get(ziel)
                    if zf:
                        zf["value"] = ""
            if ist_gewaehlt or not grp.get("mehrfachauswahl", True):
                SkipRuleEngine.ueberspringe_folgefelder(session, cid, ist_gewaehlt, ueberschreibe_wert=True)

        cls._aktualisiere_gruppen_seit_feld(session, grp, neue_tokens, ueberschreibe_wert=True)
        return list(dict.fromkeys(opt["id"] for opt in grp["optionen"]))

    @classmethod
    def _wende_virtuelle_auswahl_an(
        cls, session: dict, grp: dict, tokens: set[str], ueberschreibe: bool
    ) -> list[str]:
        gewaehlt = next((o["value"] for o in grp["optionen"] if o["value"] in tokens), "")
        grp["ausgewaehlt"] = gewaehlt
        feld_map = {f["semanticName"]: f for f in session["fields"]}

        for opt in grp["optionen"]:
            ist_aktiv = bool(gewaehlt) and opt["value"] == gewaehlt
            for fname in opt.get("felder", [opt["id"]]):
                feld = feld_map.get(fname)
                if not feld:
                    continue
                if ist_aktiv:
                    if ueberschreibe and feld["value"] == "":
                        feld["value"] = None
                elif ueberschreibe or feld["value"] is None:
                    feld["value"] = ""

        return cls.gruppen_feld_ids(grp)

    @staticmethod
    def _finde_radio_auswahl(grp: dict, tokens: set[str]) -> tuple[str, str]:
        for opt in grp["optionen"]:
            token = opt.get("value") or opt["id"]
            if token in tokens:
                return (opt.get("value") or opt["label"]), opt.get("label", "")
        return "", ""

    @staticmethod
    def _ist_ledig_option(opt: dict) -> bool:
        hinweis = f"{opt.get('id', '')} {opt.get('label', '')}".lower()
        return any(w in hinweis for w in ["ledig", "single", "أعزب", "عزباء", "bekar"])

    @classmethod
    def _aktualisiere_gruppen_seit_feld(
        cls, session: dict, grp: dict, ausgewaehlte_ids: set[str], ueberschreibe_wert: bool = False
    ) -> None:
        """Steuert das nachfolgende Datumsfeld zum Familienstand abhängig von der gewählten Option."""
        namen = " ".join(f"{o.get('id', '')} {o.get('label', '')}".lower() for o in grp.get("optionen", []))
        if not any(w in namen for w in ["verheiratet", "geschieden", "verwitwet", "lebenspartnerschaft", "getrennt"]):
            return

        hat_aktiven_status = any(
            opt["id"] in ausgewaehlte_ids and not cls._ist_ledig_option(opt)
            for opt in grp.get("optionen", [])
        )
        gruppen_ids = [o["id"] for o in grp.get("optionen", [])]
        fields = session["fields"]
        letzter_idx = max((i for i, f in enumerate(fields) if f["semanticName"] in gruppen_ids), default=-1)
        if letzter_idx == -1:
            return

        for nachbar in fields[letzter_idx + 1: letzter_idx + 5]:
            n_name = nachbar["semanticName"]
            n_frage = session.get("ki_fragen", {}).get(n_name, "").lower()
            if nachbar.get("type") not in ("CheckBox", "RadioButton") and any(
                w in n_name.lower() or w in n_frage for w in ["seit", "datum", "منذ", "tarih", "since"]
            ):
                if hat_aktiven_status:
                    if nachbar["value"] == "":
                        nachbar["value"] = None
                elif ueberschreibe_wert or nachbar["value"] is None:
                    nachbar["value"] = ""
                break
