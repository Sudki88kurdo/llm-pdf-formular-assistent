from app.utils.field_validator import FieldValidator


class ChoiceGroupBuilder:
    """Bereitet Checkbox-Gruppen sowie RadioButtons als Auswahlgruppen auf und ordnet zugehörige Detailfelder zu."""

    @staticmethod
    def _ist_ja_nein_paar(optionen: list[dict]) -> bool:
        if len(optionen) != 2:
            return False
        labels = [o.get("label", "") for o in optionen]
        return (FieldValidator.ist_ja(labels[0]) and FieldValidator.ist_nein(labels[1])) or (
            FieldValidator.ist_nein(labels[0]) and FieldValidator.ist_ja(labels[1])
        )

    @classmethod
    def initialisiere_gruppen(
        cls,
        fields: list,
        rohe_gruppen: list,
        fragen_dict: dict,
        pflicht_set: set,
        pflicht_label: str,
        unterschrift_auswahl: dict | None = None
    ) -> tuple[list, list]:
        """Erzeugt geprüfte Auswahlgruppen und fasst deren Felder in einer zusammenhängenden Reihenfolge zusammen."""
        auswahl_felder = {
            f["semanticName"]: f for f in fields if f.get("type") in ("CheckBox", "RadioButton")
        }
        validierte_gruppen = []
        abgedeckte_ids = set()

        for grp in (rohe_gruppen or []):
            optionen = cls._baue_gruppen_optionen(grp, auswahl_felder)
            if len(optionen) < 2:
                continue

            eindeutige_ids = list(dict.fromkeys(o["id"] for o in optionen))
            is_radio = len(eindeutige_ids) == 1 and auswahl_felder[eindeutige_ids[0]].get("type") == "RadioButton"
            ist_einzelwahl = is_radio or cls._ist_ja_nein_paar(optionen)
            frage = grp.get("frage", "").strip()
            if not frage:
                frage = fragen_dict.get(eindeutige_ids[0], "").strip() or (
                    "Bitte wählen Sie eine Option aus:" if ist_einzelwahl else "Bitte wählen Sie die zutreffenden Optionen aus:"
                )
            if any(o["id"] in pflicht_set for o in optionen) and "*" not in frage:
                frage = f"{frage.rstrip()} {pflicht_label}"

            gepaart = {} if is_radio else cls._ermittle_gepaarte_detailfelder(fields, eindeutige_ids, optionen)

            validierte_gruppen.append({
                "frage": frage,
                "mehrfachauswahl": not ist_einzelwahl,
                "is_radio": is_radio,
                "optionen": optionen,
                "gepaarte_felder": gepaart
            })
            abgedeckte_ids.update(eindeutige_ids)

        for f in fields:
            fname = f["semanticName"]
            if f.get("type") == "RadioButton" and fname not in abgedeckte_ids:
                r_opts = f.get("radio_options") or []
                if len(r_opts) >= 2:
                    frage = fragen_dict.get(fname, f"Bitte wählen Sie eine Option für '{fname}':")
                    validierte_gruppen.append({
                        "frage": frage,
                        "mehrfachauswahl": False,
                        "is_radio": True,
                        "optionen": [{"id": fname, "value": o["value"], "label": o["label"]} for o in r_opts],
                        "gepaarte_felder": {}
                    })
                    abgedeckte_ids.add(fname)

        virtuelle_grp = cls._baue_unterschrift_gruppe(fields, unterschrift_auswahl, abgedeckte_ids)
        if virtuelle_grp:
            validierte_gruppen.append(virtuelle_grp)

        fields = cls._sortiere_gruppen_felder(fields, validierte_gruppen)
        return fields, validierte_gruppen

    @staticmethod
    def _baue_unterschrift_gruppe(fields: list, rohe_auswahl: dict | None, abgedeckte_ids: set) -> dict | None:
        """Erstellt bei mehreren Unterschriftsfeldern am Dokumentende eine vorgelagerte Personenauswahl."""
        feld_map = {f["semanticName"]: f for f in fields}
        optionen, gesehen = [], set()
        if isinstance(rohe_auswahl, dict):
            for opt in rohe_auswahl.get("optionen", []):
                label = str(opt.get("label", "")).strip()
                felder = [
                    fn for fn in opt.get("felder", [])
                    if fn in feld_map and fn not in abgedeckte_ids and fn not in gesehen
                    and feld_map[fn].get("type") not in ("CheckBox", "RadioButton")
                ]
                if label and felder:
                    gesehen.update(felder)
                    optionen.append({"id": felder[0], "value": f"signer_{len(optionen)}", "label": label, "felder": felder})

        if len(optionen) < 2:
            kand = [
                f for f in fields[-4:]
                if f["semanticName"] not in abgedeckte_ids
                and f.get("type") not in ("CheckBox", "RadioButton")
                and "unterschrift" in f["semanticName"].lower()
            ]
            if len(kand) < 2 or len({f.get("page") for f in kand}) > 1:
                return None
            optionen = [
                {
                    "id": f["semanticName"],
                    "value": f"signer_{i}",
                    "label": "Betreuerin / Betreuer / Vormund" if any(w in f["semanticName"].lower() for w in ("betreuer", "vormund"))
                    else ("Antragstellende Person" if i == 0 else f"Weitere Person ({i + 1})"),
                    "felder": [f["semanticName"]]
                }
                for i, f in enumerate(kand)
            ]

        frage = (str(rohe_auswahl.get("frage", "")).strip() if isinstance(rohe_auswahl, dict) else "") or "Wer unterschreibt das Formular?"
        return {
            "frage": frage,
            "mehrfachauswahl": False,
            "is_radio": True,
            "is_virtual": True,
            "ausgewaehlt": None,
            "optionen": optionen,
            "gepaarte_felder": {}
        }

    @staticmethod
    def _baue_gruppen_optionen(grp: dict, auswahl_felder: dict) -> list[dict]:
        optionen = []
        radio_zaehler: dict[str, int] = {}

        for opt in grp.get("optionen", []):
            oid = opt.get("id")
            if oid not in auswahl_felder:
                continue

            feld_obj = auswahl_felder[oid]
            if feld_obj.get("type") == "RadioButton":
                r_opts = feld_obj.get("radio_options") or []
                raw_val = str(opt.get("value", "")).strip()
                idx = radio_zaehler.get(oid, 0)
                radio_zaehler[oid] = idx + 1

                passendes_r = next((r for r in r_opts if r["value"] == raw_val), None)
                if not passendes_r and idx < len(r_opts):
                    passendes_r = r_opts[idx]

                token = passendes_r["value"] if passendes_r else (raw_val or oid)
                optionen.append({"id": oid, "value": token, "label": opt["label"]})
            else:
                optionen.append({"id": oid, "label": opt["label"]})

        return optionen

    _SONSTIGES_WOERTER = ("sonstig", "andere", "other", "diğer", "أخرى")

    @classmethod
    def _ist_sonstiges_feld(cls, feld_id: str, label: str) -> bool:
        hinweis = f"{feld_id.lower()} {label}"
        return any(w in hinweis for w in cls._SONSTIGES_WOERTER)

    @classmethod
    def _ermittle_gepaarte_detailfelder(
        cls, fields: list, cb_ids: list[str], optionen: list[dict] | None = None
    ) -> dict[str, list[str]]:
        """Ordnet zugehörige Text- oder Betragsfelder den Checkboxen einer Gruppe zu."""
        idx_map = {f["semanticName"]: i for i, f in enumerate(fields)}
        label_map = {o["id"]: o.get("label", "").lower() for o in (optionen or [])}
        gepaart: dict[str, list[str]] = {}
        treffer = 0

        for pos, cid in enumerate(cb_ids):
            if cid not in idx_map:
                continue
            start = idx_map[cid] + 1
            if pos + 1 < len(cb_ids) and cb_ids[pos + 1] in idx_map:
                ende = idx_map[cb_ids[pos + 1]]
                zwischen = fields[start:ende]
                if len(zwischen) == 1 and zwischen[0].get("type") not in ("CheckBox", "RadioButton"):
                    gepaart[cid] = [zwischen[0]["semanticName"]]
                    treffer += 1
            elif start < len(fields):
                nachfolger = fields[start]
                selbe_seite = nachfolger.get("page") == fields[idx_map[cid]].get("page")
                ist_text = nachfolger.get("type") not in ("CheckBox", "RadioButton")
                if ist_text and selbe_seite and (treffer >= 2 or cls._ist_sonstiges_feld(cid, label_map.get(cid, ""))):
                    gepaart[cid] = [nachfolger["semanticName"]]

        if treffer >= 2:
            return gepaart
        return {k: v for k, v in gepaart.items() if cls._ist_sonstiges_feld(k, label_map.get(k, ""))}

    @staticmethod
    def _sortiere_gruppen_felder(fields: list, validierte_gruppen: list) -> list:
        feld_map = {f["semanticName"]: f for f in fields}
        for grp in validierte_gruppen:
            if grp.get("is_radio") and not grp.get("is_virtual"):
                continue
            grp_ids = list(dict.fromkeys(
                fn for opt in grp["optionen"] for fn in opt.get("felder", [opt["id"]]) if fn in feld_map
            ))
            grp_set = set(grp_ids)
            sortiert = [feld_map[cid] for cid in grp_ids]
            fields_neu, eingefuegt = [], False
            for f in fields:
                if f["semanticName"] in grp_set:
                    if not eingefuegt:
                        fields_neu.extend(sortiert)
                        eingefuegt = True
                else:
                    fields_neu.append(f)
            fields = fields_neu
        return fields
