import unittest
from types import SimpleNamespace
import pymupdf as fitz

from app.utils.field_validator import FieldValidator
from app.utils.field_grouper import gruppiere_kaestchen_felder, baue_pdf_wert_mapping
from app.utils.ai_prompt_builder import AiPromptBuilder
from app.utils.ai_response_mapper import AiResponseMapper
from app.utils.choice_group_handler import ChoiceGroupHandler
from app.utils.jump_rule_extractor import JumpRuleExtractor
from app.utils.skip_rule_engine import SkipRuleEngine
from app.utils.table_block_handler import TableBlockHandler
from app.services.form_logic_service import FormLogicService
from app.services.help_service import _baue_user_prompt


class TestFieldValidator(unittest.TestCase):
    def _session(self, sprache: str = "Deutsch", fragen: dict | None = None) -> dict:
        return {"sprache": sprache, "ki_fragen": fragen or {}}

    def test_ja_nein_erkennung(self):
        self.assertTrue(FieldValidator.ist_ja("Ja"))
        self.assertTrue(FieldValidator.ist_ja("نعم"))
        self.assertTrue(FieldValidator.ist_ja("Evet"))
        self.assertTrue(FieldValidator.ist_nein("Nein"))
        self.assertTrue(FieldValidator.ist_nein("لا"))
        self.assertTrue(FieldValidator.ist_nein("Hayır"))

    def test_steuer_id(self):
        feld = {"semanticName": "steuer_id", "type": "Text"}
        fehler, wert = FieldValidator.validiere_eingabe(self._session(), feld, "12 345 678 901")
        self.assertIsNone(fehler)
        self.assertEqual(wert, "12345678901")

        fehler_kurz, _ = FieldValidator.validiere_eingabe(self._session(), feld, "12345")
        self.assertIsNotNone(fehler_kurz)

    def test_datum_kalender_validierung(self):
        feld = {"semanticName": "geburtsdatum", "type": "Text"}
        fehler_ok, _ = FieldValidator.validiere_eingabe(self._session(), feld, "29.02.2024")
        self.assertIsNone(fehler_ok)

        fehler_feb, _ = FieldValidator.validiere_eingabe(self._session(), feld, "31.02.2025")
        self.assertIsNotNone(fehler_feb)

        fehler_monat, _ = FieldValidator.validiere_eingabe(self._session(), feld, "99.99.2025")
        self.assertIsNotNone(fehler_monat)

    def test_iban(self):
        feld = {"semanticName": "iban_feld", "type": "Text"}
        fehler_ok, wert = FieldValidator.validiere_eingabe(self._session(), feld, "de89 3704 0044 0532 0130 00")
        self.assertIsNone(fehler_ok)
        self.assertEqual(wert, "DE89370400440532013000")

        fehler_falsch, _ = FieldValidator.validiere_eingabe(self._session(), feld, "DE1234")
        self.assertIsNotNone(fehler_falsch)

    def test_lateinische_schrift(self):
        feld = {"semanticName": "vorname", "type": "Text"}
        fehler, _ = FieldValidator.validiere_eingabe(self._session("Arabisch"), feld, "أحمد")
        self.assertIsNotNone(fehler)


class TestFieldGrouper(unittest.TestCase):
    def test_kaestchen_gruppieren_und_werte_verteilen(self):
        raw = [
            {"id": "IdNr_1", "semanticName": "IdNr_1", "type": "Text", "page": 1, "value": None, "_rect": SimpleNamespace(x0=10, x1=25, y0=100, width=15), "_maxlen": 2},
            {"id": "IdNr_2", "semanticName": "IdNr_2", "type": "Text", "page": 1, "value": None, "_rect": SimpleNamespace(x0=30, x1=45, y0=100, width=15), "_maxlen": 3},
        ]
        gruppiert = gruppiere_kaestchen_felder(raw)
        self.assertEqual(len(gruppiert), 1)
        self.assertEqual(len(gruppiert[0]["sub_fields"]), 2)

        gruppiert[0]["value"] = "12 345"
        mapping = baue_pdf_wert_mapping(gruppiert)
        self.assertEqual(mapping["IdNr_1"], "12")
        self.assertEqual(mapping["IdNr_2"], "345")


class TestRefactoredModules(unittest.TestCase):
    def test_json_laden_mit_markdown_fence(self):
        raw = '```json\n{"einleitung": "Hallo", "fragen": {"0": "Wie heißt du?"}}\n```'
        daten = AiResponseMapper.sicheres_json_laden(raw)
        self.assertEqual(daten["einleitung"], "Hallo")

    def test_jump_rule_deduplizierung(self):
        doppelt = [
            {"wenn_feld": "cb1", "wert": "Ja", "ueberspringe": ["f2", "f3"]},
            {"wenn_feld": "cb1", "wert": "Ja", "ueberspringe": ["f2", "f3"]},
        ]
        bereinigt = JumpRuleExtractor.dedupliziere_regeln(doppelt)
        self.assertEqual(len(bereinigt), 1)

    def test_choice_group_token_parsing(self):
        grp = {"optionen": [{"id": "cb_a", "label": "Option A"}, {"id": "cb_b", "label": "Option B"}]}
        tokens = ChoiceGroupHandler.parse_auswahl_tokens(grp, "__CBSELECT__:cb_a,cb_b||Option A, Option B")
        self.assertEqual(tokens, {"cb_a", "cb_b"})

    def test_table_block_handler_ja_nein(self):
        session = {
            "sprache": "Deutsch",
            "is_complete": True,
            "fields": [
                {"semanticName": "kind1_name", "value": "Max"},
                {"semanticName": "kind2_name", "value": ""},
            ],
            "wiederholungs_bloecke": [
                {"eintraege": [["kind1_name"], ["kind2_name"]], "freigeschaltet": [0]}
            ]
        }
        fehler = TableBlockHandler.aktualisiere_block_antwort(session, "__BLOCK_0_1__", "Ja")
        self.assertIsNone(fehler)
        self.assertIsNone(session["fields"][1]["value"])
        self.assertFalse(session["is_complete"])

    def test_skip_rule_engine_und_dialogfluss(self):
        session = {
            "sprache": "Deutsch",
            "is_complete": False,
            "fields": [
                {"id": "hat_partner", "semanticName": "hat_partner", "type": "CheckBox", "value": None},
                {"id": "partner_name", "semanticName": "partner_name", "type": "Text", "value": None},
            ],
            "ki_fragen": {
                "hat_partner": "Haben Sie einen Partner?",
                "partner_name": "Wie heißt Ihr Partner?"
            },
            "ki_abschnitte": {},
            "ki_abschluss": "Alles fertig!",
            "checkbox_gruppen": [],
            "ausschluss_logik": [],
            "skip_regeln": [{"wenn_feld": "hat_partner", "wert": "Nein", "ueberspringe": ["partner_name"]}],
            "wiederholungs_bloecke": [],
            "offene_block_frage": None,
            "offene_cb_gruppe": None
        }

        FormLogicService.verarbeite_eingabe(session, "Nein")
        step = FormLogicService.ermittle_naechste_frage(session)
        self.assertTrue(session["is_complete"])
        self.assertEqual(step["reply"], "Alles fertig!")

        FormLogicService.setze_feldwert_und_autoskip(session, session["fields"][0], "Ja", ist_bearbeitung=True)
        self.assertIsNone(session["fields"][1]["value"])

        SkipRuleEngine.ueberspringe_folgefelder(session, "hat_partner", False)
        self.assertEqual(session["fields"][1]["value"], "")

    def test_einzel_checkbox_ja_nein_optionen_und_ungueltiger_text(self):
        session = {
            "sprache": "Deutsch",
            "is_complete": False,
            "fields": [
                {"id": "neue_taetigkeit", "semanticName": "neue_taetigkeit", "type": "CheckBox", "value": None},
                {"id": "ort", "semanticName": "ort", "type": "Text", "value": None},
            ],
            "ki_fragen": {"neue_taetigkeit": "Nehmen Sie eine neue Tätigkeit auf?", "ort": "Welcher Ort?"},
            "ki_abschnitte": {},
            "ki_abschluss": "Fertig!",
            "checkbox_gruppen": [],
            "ausschluss_logik": [],
            "skip_regeln": [],
            "wiederholungs_bloecke": [],
            "offene_block_frage": None,
            "offene_cb_gruppe": None,
        }

        erster_schritt = FormLogicService.ermittle_naechste_frage(session)
        self.assertEqual(erster_schritt["options"], [{"id": "Ja", "label": "Ja"}, {"id": "Nein", "label": "Nein"}])
        self.assertFalse(erster_schritt["multi_select"])

        FormLogicService.verarbeite_eingabe(session, "jgkljlagjalkjgjdlkjsljl")
        self.assertIsNone(session["fields"][0]["value"])
        wiederholung = FormLogicService.ermittle_naechste_frage(session)
        self.assertEqual(wiederholung["chat_field_id"], "neue_taetigkeit")
        self.assertIn("Bitte wählen Sie", wiederholung["reply"])
        self.assertEqual(wiederholung["options"], [{"id": "Ja", "label": "Ja"}, {"id": "Nein", "label": "Nein"}])

        FormLogicService.verarbeite_eingabe(session, " ")
        naechster = FormLogicService.ermittle_naechste_frage(session)
        self.assertEqual(session["fields"][0]["value"], "")
        self.assertEqual(naechster["chat_field_id"], "ort")

    def test_checkbox_gruppe_ungueltiger_text_und_ueberspringen(self):
        session = {
            "sprache": "Deutsch",
            "is_complete": False,
            "fields": [
                {"id": "cb_strom", "semanticName": "cb_strom", "type": "CheckBox", "value": None},
                {"id": "cb_gas", "semanticName": "cb_gas", "type": "CheckBox", "value": None},
                {"id": "notiz", "semanticName": "notiz", "type": "Text", "value": None},
            ],
            "ki_fragen": {"notiz": "Sonstige Hinweise?"},
            "ki_abschnitte": {},
            "ki_abschluss": "Fertig!",
            "checkbox_gruppen": [{
                "frage": "Womit heizen Sie?",
                "mehrfachauswahl": True,
                "optionen": [{"id": "cb_strom", "label": "Strom"}, {"id": "cb_gas", "label": "Gas"}],
                "gepaarte_felder": {},
            }],
            "ausschluss_logik": [],
            "skip_regeln": [],
            "wiederholungs_bloecke": [],
            "offene_block_frage": None,
            "offene_cb_gruppe": None,
        }

        schritt = FormLogicService.ermittle_naechste_frage(session)
        self.assertEqual(schritt["chat_field_id"], "__CBGROUP_0__")

        FormLogicService.verarbeite_eingabe(session, "irgendein quatsch")
        self.assertIsNone(session["fields"][0]["value"])
        erneut = FormLogicService.ermittle_naechste_frage(session)
        self.assertEqual(erneut["chat_field_id"], "__CBGROUP_0__")
        self.assertIn("Ungültige Eingabe", erneut["reply"])
        self.assertEqual(len(erneut["options"]), 2)

        FormLogicService.verarbeite_eingabe(session, " ")
        weiter = FormLogicService.ermittle_naechste_frage(session)
        self.assertEqual(weiter["chat_field_id"], "notiz")

    def test_einzel_checkbox_nein_ueberspringt_unterfelder_und_xfa_namen(self):
        lesbar = AiResponseMapper.bereinige_feldname(
            "topmostSubform[0].Page2[0].Frage-3\\.1[0].Ausbildung[0].Bezeichnung-Ausbild-3\\.1\\.2[0]"
        )
        self.assertIn("Bezeichnung", lesbar)
        self.assertNotEqual(lesbar, "2")

        raw_fields = [
            {"id": "cb_ausb", "semanticName": "top.Page2.Ausb.Schulausb[0]", "type": "CheckBox", "page": 2, "x0": 82.0, "y0": 137.0, "value": None},
            {"id": "bez1", "semanticName": "top.Page2.Ausb.Bez1[0]", "type": "Text", "page": 2, "x0": 99.0, "y0": 163.0, "value": None},
            {"id": "von1", "semanticName": "top.Page2.Ausb.Von1[0]", "type": "Text", "page": 2, "x0": 419.0, "y0": 163.0, "value": None},
            {"id": "bis1", "semanticName": "top.Page2.Ausb.Bis1[0]", "type": "Text", "page": 2, "x0": 498.0, "y0": 163.0, "value": None},
            {"id": "bez2", "semanticName": "top.Page2.Ausb.Bez2[0]", "type": "Text", "page": 2, "x0": 99.0, "y0": 181.0, "value": None},
            {"id": "von2", "semanticName": "top.Page2.Ausb.Von2[0]", "type": "Text", "page": 2, "x0": 419.0, "y0": 181.0, "value": None},
            {"id": "bis2", "semanticName": "top.Page2.Ausb.Bis2[0]", "type": "Text", "page": 2, "x0": 498.0, "y0": 181.0, "value": None},
            {"id": "cb_next", "semanticName": "top.Page2.Sonst.Next[0]", "type": "CheckBox", "page": 2, "x0": 82.0, "y0": 219.0, "value": None},
        ]
        ki_daten = {
            "einleitung": "", "abschnitte": {}, "abschluss": "Fertig",
            "fragen": {"top.Page2.Ausb.Schulausb[0]": "Ausbildung?", "top.Page2.Sonst.Next[0]": "Sonstige?"},
            "checkbox_gruppen": [], "skip_regeln": [], "wiederholungs_bloecke": [],
            "pflichtfelder": [], "behoerden_felder": [], "unterschrift_auswahl": None,
        }
        fields, bloecke, cb_gruppen = FormLogicService.bereite_struktur_vor(raw_fields, ki_daten, "Deutsch")
        session = {
            "sprache": "Deutsch", "is_complete": False, "fields": fields,
            "ki_fragen": ki_daten["fragen"], "ki_abschnitte": {}, "ki_abschluss": "Fertig",
            "checkbox_gruppen": cb_gruppen, "ausschluss_logik": [], "skip_regeln": ki_daten["skip_regeln"],
            "wiederholungs_bloecke": bloecke, "offene_block_frage": None, "offene_cb_gruppe": None,
        }

        FormLogicService.ermittle_naechste_frage(session)
        FormLogicService.verarbeite_eingabe(session, "__CBSELECT__:Nein||Nein")
        naechster = FormLogicService.ermittle_naechste_frage(session)
        self.assertEqual(naechster["chat_field_id"], "top.Page2.Sonst.Next[0]")

    def test_rettung_einzelner_checkbox_uebersetzung_und_fehlende_liste(self):
        extracted = [
            {"id": "cb1", "semanticName": "cb1", "type": "CheckBox", "pdf_label": "absolviert Schulausbildung"},
            {"id": "cb2", "semanticName": "cb2", "type": "CheckBox", "pdf_label": "Freiwilligendienst"},
        ]
        index_map = {"0": "cb1", "1": "cb2"}
        raw_json = '{"einleitung":"مرحبا","fragen":{},"checkbox_gruppen":[{"frage":"هل يدرس الطفل حالياً؟","mehrfachauswahl":false,"optionen":[{"id":"0","label":"نعم"}]}]}'
        gemappt = AiResponseMapper.mappe_ki_antwort(raw_json, extracted, index_map, "Arabisch")
        self.assertEqual(gemappt["fragen"]["cb1"], "هل يدرس الطفل حالياً؟")
        self.assertEqual([x[0] for x in gemappt["_fehlende_uebersetzungen"]], ["cb2"])

    def test_leerzeile_vor_benoetigte_unterlagen(self):
        roh = "Dieses Formular erfasst Ihre Wohnkosten.\n**Benötigte Unterlagen:** Mietvertrag."
        formatiert = AiResponseMapper.formatiere_einleitung(roh)
        self.assertIn("Wohnkosten.\n\n**Benötigte Unterlagen:**", formatiert)

        roh_ohne_bold = "Dieses Formular erfasst Ihre Wohnkosten.\nBenötigte Unterlagen: Mietvertrag."
        self.assertIn("Wohnkosten.\n\nBenötigte Unterlagen:", AiResponseMapper.formatiere_einleitung(roh_ohne_bold))

    def test_hinweistext_extraktion_und_analyse_prompt(self):
        doc = fitz.open()
        p1 = doc.new_page()
        p1.insert_text((50, 50), "Formularseite mit Feldern: Vorname und Nachname.")
        p2 = doc.new_page()
        p2.insert_text((50, 50), "Bitte reichen Sie zusätzlich die Anlage Kind sowie eine Schulbescheinigung als Nachweis ein.")
        p2.insert_text((50, 120), "Hinweise zum Datenschutz nach DSGVO Art. 13 finden Sie auf unserer Website.")
        pdf_bytes = doc.tobytes()
        doc.close()

        extracted = [{"id": "vorname", "semanticName": "vorname", "page": 1, "type": "Text"}]
        hinweise = AiPromptBuilder.extrahiere_hinweistext(pdf_bytes, extracted, max_zeichen=500)
        self.assertIn("Anlage Kind", hinweise)
        self.assertNotIn("DSGVO", hinweise)

        prompt = AiPromptBuilder.baue_analyse_prompt(["0 (S.1, Text): vorname"], "Deutsch", "Seite 1:\nVorname", hinweise)
        self.assertIn("ZUSÄTZLICHE HINWEISE (NICHT-FELD-SEITEN):", prompt)
        self.assertIn("Anlage Kind", prompt)

    def test_help_prompt_enthaelt_einleitung_label_und_hinweis(self):
        prompt = _baue_user_prompt(
            feld_id="top.Page2.Oeffentlicher-Dienst-5\\.1[0]",
            ursprungs_frage="Arbeiten Sie im öffentlichen Dienst?",
            nutzer_frage="Was zählt zum öffentlichen Dienst?",
            sprache="Deutsch",
            einleitung="Mit diesem Formular beantragen Sie Kindergeld. **Benötigte Unterlagen:** Anlage Kind.",
            pdf_label="Tätigkeit im öffentlichen Dienst (z. B. Beamter)",
            pdf_hinweise=(
                "Auszahlungsbeschränkung: Kindergeld wird nur sechs Monate rückwirkend gezahlt.\n"
                "Zu 5: Tätigkeit im öffentlichen Dienst bedeutet eine Tätigkeit als Beamter oder Beschäftigte des Bundes."
            ),
            verlauf=[
                {"role": "user", "feld": "Nachname", "text": "Ich habe meinen Nachnamen geändert, alt oder neu?"},
                {"role": "assistant", "feld": "Nachname", "text": "Bitte tragen Sie Ihren aktuellen Nachnamen ein."},
            ],
        )
        self.assertIn("Formularkontext: Mit diesem Formular beantragen Sie Kindergeld.", prompt)
        self.assertIn("Bisheriges Gespräch:\n- Nutzer (Nachname): Ich habe meinen Nachnamen geändert", prompt)
        self.assertIn("Aktuelles Feld: Oeffentlicher Dienst 5.1", prompt)
        self.assertIn("Hinweis im Formular: Tätigkeit im öffentlichen Dienst", prompt)
        self.assertIn("Zusatzhinweis: Zu 5: Tätigkeit im öffentlichen Dienst", prompt)
        self.assertNotIn("sechs Monate rückwirkend", prompt)


if __name__ == "__main__":
    unittest.main()
