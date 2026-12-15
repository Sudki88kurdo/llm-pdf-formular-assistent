import re


def berechne_kaestchen_laenge(widget) -> int:
    maxlen = getattr(widget, "text_maxlen", 0)
    if maxlen and 1 <= maxlen <= 5:
        return maxlen
    return 0


def sind_gleiche_feldgruppe(name1: str, name2: str) -> bool:
    stamm1 = re.sub(r'[\d_\-\.\[\]]+$', '', name1).strip()
    stamm2 = re.sub(r'[\d_\-\.\[\]]+$', '', name2).strip()
    return bool(stamm1) and stamm1 == stamm2


def _ist_kaestchen_feld(field: dict) -> bool:
    return (
        field["type"] == "Text"
        and field["_rect"].width < 80
        and field["_maxlen"] > 0
    )


def gruppiere_kaestchen_felder(raw_fields: list) -> list:
    """Fasst nebeneinanderliegende Teilkästchen desselben Eingabefeldes zu einem gemeinsamen Feld zusammen."""
    grouped_fields = []
    i = 0
    while i < len(raw_fields):
        curr = raw_fields[i]

        if _ist_kaestchen_feld(curr):
            gruppe = [curr]
            j = i + 1
            while j < len(raw_fields):
                nxt = raw_fields[j]
                gleiche_seite = (nxt["page"] == curr["page"])
                gleiche_zeile = abs(nxt["_rect"].y0 - curr["_rect"].y0) < 5.0
                direkt_daneben = 0 <= (nxt["_rect"].x0 - gruppe[-1]["_rect"].x1) < 35.0

                if (
                    _ist_kaestchen_feld(nxt)
                    and gleiche_seite
                    and gleiche_zeile
                    and direkt_daneben
                    and sind_gleiche_feldgruppe(curr["id"], nxt["id"])
                ):
                    gruppe.append(nxt)
                    j += 1
                else:
                    break

            if len(gruppe) > 1:
                sub_fields = [{"id": g["id"], "max_len": g["_maxlen"]} for g in gruppe]
                gesamt_laenge = sum(g["_maxlen"] for g in gruppe)
                grouped_fields.append({
                    "id": curr["id"],
                    "semanticName": curr["id"],
                    "type": f"Text (Gruppenfeld aus {len(gruppe)} Kästchen, insgesamt {gesamt_laenge} Zeichen)",
                    "page": curr["page"],
                    "x0": curr.get("x0", 0),
                    "y0": curr.get("y0", 0),
                    "value": None,
                    "sub_fields": sub_fields
                })
                i = j
                continue

        curr.pop("_rect", None)
        curr.pop("_maxlen", None)
        grouped_fields.append(curr)
        i += 1

    return grouped_fields


def baue_pdf_wert_mapping(fields: list) -> dict:
    """Teilt erfasste Gruppenantworten passend auf die einzelnen Teilkästchen im PDF auf."""
    field_values = {}
    for f in fields:
        val = f.get("value")
        if val is None:
            continue

        if "sub_fields" in f:
            clean_val = str(val).replace(" ", "").replace("-", "").replace("/", "")
            pos = 0
            for sub in f["sub_fields"]:
                length = sub["max_len"]
                teil_wert = clean_val[pos:pos + length] if pos < len(clean_val) else ""
                field_values[sub["id"]] = teil_wert
                pos += length
        else:
            field_values[f["id"]] = str(val)
            field_values[f["semanticName"]] = str(val)

    return field_values
