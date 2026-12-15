class SkipRuleEngine:
    """Steuert bedingte Abhängigkeiten zwischen Formularfeldern beim Beantworten und Korrigieren."""

    @classmethod
    def ueberspringe_folgefelder(
        cls, session: dict, feld_name: str, ist_ja: bool, ueberschreibe_wert: bool = False
    ) -> None:
        for f in cls.finde_skip_ziele(session, feld_name, ist_ja):
            if ueberschreibe_wert or f["value"] is None:
                f["value"] = "Off" if f.get("type") in ("CheckBox", "RadioButton") else ""

    @classmethod
    def oeffne_folgefelder(cls, session: dict, feld_name: str, war_ja: bool) -> None:
        for f in cls.finde_skip_ziele(session, feld_name, war_ja):
            if f["value"] in ("", "Off"):
                f["value"] = None

    @classmethod
    def wende_ausschluss_an(cls, session: dict, gewaehltes_feld: str) -> None:
        feld_map = {f["semanticName"]: f for f in session["fields"]}
        for gruppe in session.get("ausschluss_logik", []):
            if gewaehltes_feld not in gruppe:
                continue
            for anderer_name in gruppe:
                feld = feld_map.get(anderer_name)
                if anderer_name != gewaehltes_feld and feld and feld["value"] is None:
                    feld["value"] = "Off"
                    cls.ueberspringe_folgefelder(session, anderer_name, False)

    @staticmethod
    def finde_skip_ziele(session: dict, feld_name: str, ist_ja: bool) -> list[dict]:
        """Ermittelt abhängige Folgefelder aus Sprungregeln und festen Formularmustern."""
        fields = session["fields"]
        feld_map = {f["semanticName"]: f for f in fields}
        ziele, gesehen = [], set()
        wert_str = "Ja" if ist_ja else "Nein"
        aktuelles = feld_map.get(feld_name)
        aktueller_feld_wert = str(aktuelles["value"] or "") if aktuelles else ""

        for regel in session.get("skip_regeln", []):
            if regel["wenn_feld"] == feld_name and regel["wert"] == wert_str:
                req_radio = regel.get("radio_value")
                if req_radio and ist_ja and aktueller_feld_wert != req_radio:
                    continue
                for ziel_name in regel["ueberspringe"]:
                    ziel_feld = feld_map.get(ziel_name)
                    if ziel_feld and ziel_name not in gesehen:
                        ziele.append(ziel_feld)
                        gesehen.add(ziel_name)

        idx = next((i for i, f in enumerate(fields) if f["semanticName"] == feld_name), -1)
        if idx == -1:
            return ziele

        frage = session.get("ki_fragen", {}).get(feld_name, "").lower()
        feld_hinweis = f"{feld_name.lower()} {frage}"

        if ist_ja and any(w in feld_hinweis for w in ["ledig", "أعزب", "bekar", "single"]):
            for nachbar in fields[idx + 1: idx + 8]:
                n_name = nachbar["semanticName"]
                n_frage = session.get("ki_fragen", {}).get(n_name, "").lower()
                if nachbar.get("type") not in ("CheckBox", "RadioButton") and any(
                    w in n_name.lower() or w in n_frage for w in ["seit", "datum", "منذ", "tarih", "since"]
                ):
                    if n_name not in gesehen:
                        ziele.append(nachbar)
                        gesehen.add(n_name)
                    break

        if not ist_ja and any(w in feld_hinweis for w in ["vermieter", "direkt an die", "überwiesen werden", "landlord", "ev sahibi", "المؤجر"]):
            for nachbar in fields[idx + 1: idx + 10]:
                n_name = nachbar["semanticName"]
                if nachbar.get("type") in ("CheckBox", "RadioButton") or n_name in session.get("ki_abschnitte", {}):
                    break
                if n_name not in gesehen:
                    ziele.append(nachbar)
                    gesehen.add(n_name)
            return ziele

        if not ist_ja and idx + 1 < len(fields):
            naechstes = fields[idx + 1]
            n_name = naechstes["semanticName"]
            if naechstes.get("type") not in ("CheckBox", "RadioButton"):
                n_frage = session.get("ki_fragen", {}).get(n_name, "").lower()
                if any(w in n_frage for w in ["falls eine andere", "andere person", "abweichend", "kontoinhaber", "شخص آخر", "başka bir", "another person"]):
                    if n_name not in gesehen:
                        ziele.append(naechstes)
                        gesehen.add(n_name)

        return ziele
