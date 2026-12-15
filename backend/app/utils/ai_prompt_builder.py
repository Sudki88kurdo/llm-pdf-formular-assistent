import json
import pymupdf as fitz


class AiPromptBuilder:
    """Erstellt den Textkontext der relevanten Formularseiten sowie den Analyseauftrag für das Sprachmodell."""

    _HINWEIS_KEYWORDS = (
        "anlage", "antrag", "formular", "vordruck", "beiblatt", "merkblatt",
        "nachweis", "unterlage", "beleg", "bescheinigung", "urkunde", "kopie",
        "beifügen", "vorlegen", "einreichen", "mitbringen", "erforderlich",
        "notwendig", "voraussetzung", "ausfüll", "hinweis", "unterschrift",
        "vollmacht", "frist", "rückwirkend", "anspruch", "leistung", "gebühr",
        "auszahlung", "mitteil", "ausland",
    )
    _IGNORIER_KEYWORDS = (
        "datenschutz", "dsgvo", "art. 6", "art. 13", "art. 14",
        "personenbezogene daten", "verantwortliche stelle", "aufbewahrungsfrist",
        "impressum", "barrierefreiheit", "online-angebot", "online-portal",
        "bundid", "elektronische identifizierung",
    )

    @staticmethod
    def extrahiere_formulartext(pdf_bytes: bytes, extracted_fields: list) -> str:
        """Liest den gedruckten Seitentext ausschließlich von Seiten mit ausfüllbaren Feldern aus."""
        seiten = {f.get("page", 1) for f in extracted_fields}
        doc = fitz.open("pdf", pdf_bytes)
        try:
            teile = [
                f"Seite {i + 1}:\n{page.get_text('text').strip()}"
                for i, page in enumerate(doc)
                if (i + 1) in seiten
            ]
            return "\n\n".join(t for t in teile if t)
        finally:
            doc.close()

    @classmethod
    def extrahiere_hinweistext(cls, pdf_bytes: bytes, extracted_fields: list, max_zeichen: int = 2200) -> str:
        """Extrahiert relevante Hinweistexte von Nicht-Feld-Seiten (z. B. Anlagen, Nachweise, weitere Anträge)."""
        seiten = {f.get("page", 1) for f in extracted_fields}
        doc = fitz.open("pdf", pdf_bytes)
        try:
            absaetze = []
            for i, page in enumerate(doc):
                if (i + 1) in seiten:
                    continue
                for block in page.get_text("blocks"):
                    text = " ".join(block[4].split())
                    klein = text.lower()
                    if len(text) < 35 or any(w in klein for w in cls._IGNORIER_KEYWORDS):
                        continue
                    if max_zeichen > 0 and not any(w in klein for w in cls._HINWEIS_KEYWORDS):
                        continue
                    absaetze.append(text)
        finally:
            doc.close()

        if not absaetze:
            return ""
        if max_zeichen <= 0:
            return "\n".join(absaetze)

        gesammelt, laenge = [], 0
        for absatz in absaetze:
            if gesammelt and laenge + len(absatz) + 1 > max_zeichen:
                break
            eintrag = absatz[:max_zeichen] if not gesammelt and len(absatz) > max_zeichen else absatz
            gesammelt.append(eintrag)
            laenge += len(eintrag) + 1
        return "\n".join(gesammelt)

    @staticmethod
    def erstelle_index_map_und_liste(extracted_fields: list) -> tuple[dict, list[str]]:
        """Ordnet jedem extrahierten PDF-Feld eine kurze numerische Kennung für die Modellanfrage zu."""
        index_map = {str(i): f["semanticName"] for i, f in enumerate(extracted_fields)}
        kompakte_feldliste = []
        for i, f in enumerate(extracted_fields):
            eintrag = f"{i} (S.{f.get('page', 1)}, {f.get('type', 'Text')}): {f['semanticName']}"
            if f.get("type") == "RadioButton" and f.get("radio_options"):
                opts = ", ".join(f"{o['value']}='{o['label']}'" for o in f["radio_options"])
                eintrag += f" [Radio: {opts}]"
            elif f.get("pdf_label"):
                eintrag += f" [Text: '{f['pdf_label']}']"
            kompakte_feldliste.append(eintrag)
        return index_map, kompakte_feldliste

    @classmethod
    def baue_analyse_prompt(
        cls,
        kompakte_feldliste: list[str],
        sprache: str,
        pdf_text: str = "",
        hinweis_text: str = "",
    ) -> str:
        """Erzeugt den strukturierten JSON-Analyseauftrag für deutsche Behördenformulare."""
        feldliste_json = json.dumps(kompakte_feldliste, ensure_ascii=False)
        text_block = f"\nPDF-TEXT:\n{pdf_text}\n" if pdf_text else ""
        hinweis_block = f"\nZUSÄTZLICHE HINWEISE (NICHT-FELD-SEITEN):\n{hinweis_text}\n" if hinweis_text else ""

        return f"""Analysiere dieses deutsche Behördenformular anhand von Seitentext und Feldliste.
Antworte ausschließlich als kompaktes JSON auf "{sprache}".
Verwende keinerlei Emojis und keine Gedankenstriche. Formuliere alle Sätze sachlich, klar und präzise.
Verwende als Schlüssel und Referenzen ausschließlich die numerischen IDs ("0", "1", ...).
{text_block}{hinweis_block}
FELDLISTE:
{feldliste_json}

Regeln:
1. "einleitung": Sachliche, gut verständliche Einleitung auf "{sprache}": zuerst drei bis vier klare Sätze zum Zweck des Formulars (nenne dabei auch wichtige Hinweise aus den Nicht-Feld-Seiten zu weiteren erforderlichen Anträgen, Anlagen oder ergänzenden Leistungen); falls das Formular Anlagen oder Nachweise verlangt, getrennt durch eine Leerzeile (`\\n\\n`) eine kurze Übersicht (zum Beispiel `"\\n\\n**Benötigte Unterlagen:** ..."` übersetzt in "{sprache}").
2. "abschnitte": Erste Feld-ID jedes Hauptabschnitts mit `"**Abschnittstitel:** Kurze sachliche Erklärung."` (ein bis zwei Sätze ohne Emojis).
3. "fragen": Kurze, klare Frage (mit "?" bzw. "؟") vollständig auf "{sprache}" übersetzt für jedes Feld außerhalb von `checkbox_gruppen` mit mindestens 2 Optionen. Zwingend auch für jede einzelne CheckBox (als direkte Ja/Nein-Frage auf "{sprache}" ohne unübersetzten deutschen Text), für alle Felder aus `unterschrift_auswahl` und für die erste Zeile (`eintraege[0]`) jedes `wiederholungs_bloecke`-Eintrags:
   - Halte dich bei Tabellen genau an `[Text: '...']` (ein Feld entspricht genau einer Spalte) auf "{sprache}".
   - Binde den Abschnittskontext kurz ein und nenne keine technischen Feldnamen.
   - Gib bei Formatfeldern das erwartete Muster an (`TT.MM.JJJJ`, `11 Ziffern`, `DE...`, `5 Ziffern`).
   - Formuliere offene Bezugsfelder neutral (zum Beispiel `"Seit wann besteht dieser Familienstand (TT.MM.JJJJ)?"`).
4. "abschluss": Ein kurzer sachlicher Abschlusssatz auf "{sprache}" ohne Emojis.
5. "checkbox_gruppen": Bündele zusammengehörige CheckBoxen (nur Gruppen ab 2 Optionen) und alle `RadioButton`-Felder als Auswahlgruppen. Einzelne CheckBoxen niemals hier eintragen, sondern unter `"fragen"` übersetzen:
   - CheckBox-Gruppe: `{{"frage": "Kurze Frage auf {sprache}?", "mehrfachauswahl": true, "optionen": [{{"id": "<ID>", "label": "<Bezeichnung in {sprache}>"}}]}}`
   - RadioButton-Gruppe: `{{"frage": "Kurze Frage auf {sprache}?", "mehrfachauswahl": false, "optionen": [{{"id": "<ID>", "value": "<exakter Optionswert>", "label": "<Bezeichnung in {sprache}>"}}]}}`
6. "skip_regeln": Alle bedingten Folgefelder und Sprunghinweise ("weiter mit Abschnitt/Punkt/Nr./Frage ...") als `[{{"wenn_feld":"<ID>","wert":"Ja"|"Nein","ueberspringe":["<ID>",...]}}]`.
7. "wiederholungs_bloecke": Mehrzeilige Tabellen als `[{{"startfrage":"Vollständige Ja/Nein-Frage?","zwischenfrage":"Vollständige Ja/Nein-Frage?","eintraege":[["<ID>",...],["<ID>",...]]}}]` auf "{sprache}" ohne Emojis.
8. "pflichtfelder": Zwingend erforderliche Feld-IDs ohne optionale Angaben.
9. "behoerden_felder": Nur Felder, die im Formular ausdrücklich für die interne Bearbeitung der Behörde reserviert sind (etwa Bearbeitungsvermerk, Eingangsstempel, Prüfvermerk). Niemals Antrags-, Kindergeld-, BG-, Kunden- oder Aktenzeichen-Nummern der antragstellenden Person ausschließen.
10. "unterschrift_auswahl": Bei mindestens 2 Unterschriftsbereichen am Ende `{{"frage":"Wer unterschreibt das Formular?" (in "{sprache}"),"optionen":[{{"label":"...","felder":["<ID>"]}}]}}`, sonst `null`.

JSON-Schema:
{{"einleitung":"",
  "abschnitte":{{"2":"**...:** ..."}},
  "fragen":{{"0":"...?"}},
  "abschluss":"",
  "checkbox_gruppen":[{{
    "frage":"...?",
    "mehrfachauswahl":true,
    "optionen":[{{"id":"12","label":"..."}}]
  }}],
  "skip_regeln":[{{
    "wenn_feld":"12",
    "wert":"Ja",
    "ueberspringe":["14"]
  }}],
  "wiederholungs_bloecke":[{{
    "startfrage":"...?",
    "zwischenfrage":"...?",
    "eintraege":[["20","21"],["22","23"]]
  }}],
  "pflichtfelder":[],
  "behoerden_felder":[],
  "unterschrift_auswahl":null
}}"""
