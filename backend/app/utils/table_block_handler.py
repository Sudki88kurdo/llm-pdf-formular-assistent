import re
from app.utils.field_validator import FieldValidator


class TableBlockHandler:
    """Erkennt mehrzeilige Tabellen, überträgt Spaltenfragen und steuert die Zeilenabfragen."""

    _EMOJI_PREFIX_RE = re.compile(r"^[\U0001F300-\U0001FAFF\u2600-\u27BF\s]+")
    ZEILEN_RE = re.compile(r"^(?P<prefix>.*?)(?:zeile|row|eintrag)[_\-\s]*(?P<row>\d+)(?:\[\d+\])?(?P<suffix>.*)$", re.I)
    GENERISCH_RE = re.compile(r"\b(zelle|cell|spalte|col)\s*\d*\b", re.I)

    TEXTE = {
        "Deutsch": (
            "Möchten Sie in diesem Bereich Angaben eintragen ({thema})?",
            "Möchten Sie einen Eintrag in dieser Tabelle vornehmen?",
            "Möchten Sie eine weitere Zeile in dieser Tabelle ausfüllen?",
        ),
        "Arabisch": (
            "هل ترغب في إدخال بيانات في هذا القسم ({thema})؟",
            "هل ترغب في إضافة إدخال في هذا الجدول؟",
            "هل ترغب في تعبئة سطر إضافي في هذا الجدول؟",
        ),
        "Türkisch": (
            "Bu bölüme bilgi girmek ister misiniz ({thema})?",
            "Bu tabloya bir kayıt eklemek ister misiniz?",
            "Bu tabloda yeni bir satır daha doldurmak ister misiniz?",
        ),
        "Englisch": (
            "Would you like to enter details in this section ({thema})?",
            "Would you like to add an entry to this table?",
            "Would you like to fill out another row in this table?",
        ),
    }

    @classmethod
    def _normalisiere_fragen(cls, s_frage: str, z_frage: str, sprache: str) -> tuple[str, str]:
        s_tpl, _, z_def = cls.TEXTE.get(sprache, cls.TEXTE["Deutsch"])
        z = cls._EMOJI_PREFIX_RE.sub("", z_frage or "").strip()
        z = z if z.endswith(("?", "؟")) else z_def

        s = cls._EMOJI_PREFIX_RE.sub("", s_frage or "").strip()
        if s and not s.endswith(("?", "؟")):
            s = s_tpl.format(thema=s.strip(" :"))
        return s, z

    @classmethod
    def _erkenne_tabellen(cls, fields: list) -> list[list[list[str]]]:
        """Erkennt mehrzeilige Tabellen über Feldnamen oder identische Spaltenpositionen auf einer Seite."""
        tabellen: dict[str, dict[int, list[tuple[str, str]]]] = {}
        for f in fields:
            if f.get("type") in ("CheckBox", "RadioButton"):
                continue
            m = cls.ZEILEN_RE.match(f["semanticName"])
            if m:
                tabellen.setdefault(m.group("prefix"), {}).setdefault(int(m.group("row")), []).append(
                    (f["semanticName"], m.group("suffix").lower())
                )
        ergebnis = []
        abgedeckt = set()
        for rows_map in tabellen.values():
            rows = [rows_map[r] for r in sorted(rows_map)]
            if len(rows) >= 2 and all([s for _, s in r] == [s for _, s in rows[0]] for r in rows[1:]):
                block = [[fn for fn, _ in r] for r in rows]
                ergebnis.append(block)
                abgedeckt.update(fn for z in block for fn in z)

        i, n = 0, len(fields)
        while i < n:
            if str(fields[i].get("type", "")).startswith("Text") and fields[i]["semanticName"] not in abgedeckt and "x0" in fields[i]:
                vis_rows, j = [], i
                while j < n and str(fields[j].get("type", "")).startswith("Text") and fields[j]["semanticName"] not in abgedeckt:
                    rp, ry = fields[j].get("page", 1), fields[j].get("y0", 0)
                    if vis_rows and (rp != vis_rows[-1][0] or not (8.0 <= ry - vis_rows[-1][1] <= 25.0)):
                        break
                    cur = [fields[j]]
                    k = j + 1
                    while k < n and str(fields[k].get("type", "")).startswith("Text") and fields[k]["semanticName"] not in abgedeckt:
                        if fields[k].get("page", 1) == rp and abs(fields[k].get("y0", 0) - ry) <= 6.0:
                            cur.append(fields[k])
                            k += 1
                        else:
                            break
                    if len(cur) < 2:
                        break
                    if vis_rows:
                        ref_xs = [c.get("x0", 0) for c in vis_rows[0][2]]
                        if len(cur) != len(ref_xs) or any(abs(a - c.get("x0", 0)) > 3.0 for a, c in zip(ref_xs, cur)):
                            break
                    vis_rows.append((rp, ry, cur))
                    j = k
                if len(vis_rows) >= 2:
                    ergebnis.append([[c["semanticName"] for c in r[2]] for r in vis_rows])
                    i = j
                    continue
            i += 1
        return ergebnis

    @classmethod
    def initialisiere_bloecke(
        cls, fields: list, rohe_bloecke: list, sprache: str, fragen_dict: dict | None = None
    ) -> tuple[list, list]:
        """Verbindet erkannte Tabellenstrukturen mit den Fragen aus der Analyse und ordnet die Felder zusammenhängend an."""
        feld_map = {f["semanticName"]: f for f in fields}
        _, s_def, z_def = cls.TEXTE.get(sprache, cls.TEXTE["Deutsch"])
        ki_liste = rohe_bloecke or []
        genutzte_ki, abgedeckt, kandidaten = set(), set(), []

        for eintraege in cls._erkenne_tabellen(fields):
            fset = {n for z in eintraege for n in z}
            treffer = next(
                ((i, b) for i, b in enumerate(ki_liste) if fset & {n for g in b.get("eintraege", []) for n in g}),
                None
            )
            if treffer:
                genutzte_ki.add(treffer[0])
            kb = treffer[1] if treffer else {}
            kandidaten.append((kb.get("startfrage") or s_def, kb.get("zwischenfrage") or z_def, eintraege))
            abgedeckt.update(fset)

        for i, b in enumerate(ki_liste):
            if i in genutzte_ki:
                continue
            rows, gesehen = [], set()
            for g in b.get("eintraege", []):
                valid = [n for n in g if n in feld_map and n not in abgedeckt and n not in gesehen]
                if valid:
                    rows.append(valid)
                    gesehen.update(valid)
            if len(rows) >= 2:
                abgedeckt.update(gesehen)
                kandidaten.append((b.get("startfrage", ""), b.get("zwischenfrage", ""), rows))

        bloecke = []
        idx_map = {f["semanticName"]: idx for idx, f in enumerate(fields)}
        for s_raw, z_raw, eintraege in kandidaten:
            erstes_idx = idx_map.get(eintraege[0][0], -1)
            vor_feld = fields[erstes_idx - 1] if erstes_idx > 0 else None
            hat_direkte_cb = (
                vor_feld is not None
                and vor_feld.get("type") == "CheckBox"
                and vor_feld.get("page") == fields[erstes_idx].get("page")
                and 0 <= (fields[erstes_idx].get("y0", 999) - vor_feld.get("y0", 0)) <= 36.0
            )
            s_frage, z_frage = cls._normalisiere_fragen("" if hat_direkte_cb else s_raw, z_raw, sprache)
            bloecke.append({"startfrage": s_frage, "zwischenfrage": z_frage, "eintraege": eintraege, "freigeschaltet": [] if s_frage else [0]})
            block_namen = [n for z in eintraege for n in z]
            bset = set(block_namen)
            pos = next(i for i, f in enumerate(fields) if f["semanticName"] in bset)
            rest = [f for f in fields if f["semanticName"] not in bset]
            fields = rest[:pos] + [feld_map[n] for n in block_namen] + rest[pos:]

        if fragen_dict is not None:
            cls._vererbe_spalten_fragen(bloecke, feld_map, fragen_dict)
        return fields, bloecke

    @classmethod
    def _vererbe_spalten_fragen(cls, bloecke: list[dict], feld_map: dict, fragen_dict: dict) -> None:
        for block in bloecke:
            zeilen = block["eintraege"]
            for col in range(max(len(z) for z in zeilen)):
                zellen = [z[col] for z in zeilen if col < len(z)]
                vorlage = next((fragen_dict[c] for c in zellen if c in fragen_dict and not cls.GENERISCH_RE.search(fragen_dict[c])), None)
                if not vorlage:
                    kopf = next((feld_map[c].get("pdf_label", "").strip() for c in zellen if c in feld_map and feld_map[c].get("pdf_label")), "")
                    vorlage = (kopf if kopf.endswith(("?", "؟")) else f"{kopf}?") if kopf else None
                if vorlage:
                    for c in zellen:
                        if c not in fragen_dict or cls.GENERISCH_RE.search(fragen_dict[c]):
                            fragen_dict[c] = vorlage

    @staticmethod
    def loese_block_feld_auf(session: dict, block_field_id: str) -> str | None:
        try:
            _, b, e = block_field_id.strip("_").split("_")
            return session["wiederholungs_bloecke"][int(b)]["eintraege"][int(e)][0]
        except (IndexError, ValueError, KeyError):
            return None

    @classmethod
    def aktualisiere_block_antwort(cls, session: dict, block_field_id: str, clean_text: str) -> str | None:
        """Übernimmt eine nachträgliche Änderung an einer Tabellenabfrage und öffnet oder leert die betroffenen Zeilen."""
        sprache = session.get("sprache", "Deutsch")
        wert = FieldValidator.extrahiere_auswahl_wert(clean_text) or "Nein"
        if not (FieldValidator.ist_ja(wert) or FieldValidator.ist_nein(wert)):
            return FieldValidator.ja_nein_fehler(sprache)

        _, b, e = block_field_id.strip("_").split("_")
        block, e_idx = session["wiederholungs_bloecke"][int(b)], int(e)
        session["offene_block_frage"] = None
        betroffen = {n for g in block["eintraege"][e_idx:] for n in g}

        if FieldValidator.ist_ja(wert):
            if e_idx not in block["freigeschaltet"]:
                block["freigeschaltet"].append(e_idx)
            for f in session["fields"]:
                if f["semanticName"] in betroffen and f["value"] == "":
                    f["value"] = None
            session["is_complete"] = False
        else:
            block["freigeschaltet"] = [idx for idx in block["freigeschaltet"] if idx < e_idx]
            for f in session["fields"]:
                if f["semanticName"] in betroffen:
                    f["value"] = ""
        return None
