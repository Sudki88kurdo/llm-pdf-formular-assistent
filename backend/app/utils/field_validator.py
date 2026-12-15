from datetime import datetime
import re


class FieldValidator:
    """Prüft und normalisiert Nutzereingaben hinsichtlich Schriftzeichen, Steuer-ID, Telefonnummer, Datum und IBAN."""

    JA_WOERTER = {"ja", "yes", "evet", "نعم", "j", "y", "1", "true"}
    NEIN_WOERTER = {"nein", "no", "hayır", "hayir", "لا", "n", "0", "false"}

    JA_NEIN_LABELS = {
        "Deutsch": ("Ja", "Nein"),
        "Arabisch": ("نعم", "لا"),
        "Türkisch": ("Evet", "Hayır"),
        "Englisch": ("Yes", "No"),
    }

    JA_NEIN_FEHLER = {
        "Deutsch": "Bitte wählen Sie **Ja** oder **Nein** aus oder nutzen Sie **„Überspringen“**.",
        "Arabisch": "يرجى اختيار **نعم** أو **لا** أو الضغط على **«تخطي»**.",
        "Türkisch": "Lütfen **Evet** veya **Hayır** seçin ya da **«Atla»** düğmesini kullanın.",
        "Englisch": "Please select **Yes** or **No**, or click **\"Skip\"**.",
    }

    AUSWAHL_FEHLER = {
        "Deutsch": "Ungültige Eingabe: Bitte wählen Sie eine der angezeigten Optionen aus oder nutzen Sie **„Überspringen“**.",
        "Arabisch": "إدخال غير صالح: يرجى اختيار أحد الخيارات المعروضة أو الضغط على **«تخطي»**.",
        "Türkisch": "Geçersiz giriş: Lütfen gösterilen seçeneklerden birini seçin veya **«Atla»** düğmesini kullanın.",
        "Englisch": "Invalid input: Please select one of the displayed options or click **\"Skip\"**.",
    }

    @staticmethod
    def extrahiere_auswahl_wert(raw_text: str) -> str:
        clean = (raw_text or "").strip()
        if clean.startswith("__CBSELECT__:"):
            return clean.split(":", 1)[1].split("||", 1)[0].strip()
        return clean

    @classmethod
    def ja_nein_optionen(cls, sprache: str) -> list[dict]:
        ja_label, nein_label = cls.JA_NEIN_LABELS.get(sprache, cls.JA_NEIN_LABELS["Deutsch"])
        return [{"id": "Ja", "label": ja_label}, {"id": "Nein", "label": nein_label}]

    @classmethod
    def ja_nein_fehler(cls, sprache: str) -> str:
        return cls.JA_NEIN_FEHLER.get(sprache, cls.JA_NEIN_FEHLER["Deutsch"])

    @classmethod
    def auswahl_fehler(cls, sprache: str) -> str:
        return cls.AUSWAHL_FEHLER.get(sprache, cls.AUSWAHL_FEHLER["Deutsch"])

    @classmethod
    def ist_ja(cls, text: str) -> bool:
        return cls.extrahiere_auswahl_wert(text).lower() in cls.JA_WOERTER

    @classmethod
    def ist_nein(cls, text: str) -> bool:
        return cls.extrahiere_auswahl_wert(text).lower() in cls.NEIN_WOERTER

    @classmethod
    def validiere_eingabe(cls, session: dict, feld: dict, clean_text: str) -> tuple[str | None, str]:
        """Prüft eine Feldeingabe auf formale Richtigkeit und liefert einen Fehlerhinweis oder den bereinigten Wert."""
        if not clean_text:
            return None, clean_text

        sprache = session.get("sprache", "Deutsch")
        if feld.get("type") == "CheckBox":
            if cls.ist_ja(clean_text):
                return None, "Ja"
            if cls.ist_nein(clean_text):
                return None, "Nein"
            return cls.ja_nein_fehler(sprache), clean_text

        fname = feld["semanticName"].lower()
        frage = session.get("ki_fragen", {}).get(feld["semanticName"], "").lower()

        fehler = cls._pruefe_lateinische_schrift(clean_text, sprache)
        if fehler:
            return fehler, clean_text

        if any(w in fname or w in frage for w in ["identifikationsnummer", "steuer-id", "steuer_id", "steuerliche", "idnr", "الرقم الضريبي", "vergi kimlik"]):
            return cls._pruefe_steuer_id(clean_text, sprache)

        if any(w in fname or w in frage for w in ["telefon", "rufnummer", "handy", "mobil", "fax", "phone", "هاتف", "جوال"]):
            return cls._pruefe_telefonnummer(clean_text, sprache)

        if cls._ist_datumsfeld(fname, frage):
            return cls._pruefe_datum(clean_text, sprache)

        if "iban" in fname or "iban" in frage:
            return cls._pruefe_iban(clean_text, sprache)

        return None, clean_text

    @staticmethod
    def _pruefe_lateinische_schrift(text: str, sprache: str) -> str | None:
        if re.search(r"[\u0600-\u06FF]", text):
            msg = {
                "Deutsch": "**Hinweis zur Schrift:** Bitte tragen Sie die Angaben in lateinischer Schrift genau wie in Ihrem Ausweisdokument ein.",
                "Arabisch": "**تنبيه حول الكتابة:** يرجى كتابة البيانات بالأحرف اللاتينية تماماً كما وردت في جواز السفر أو الهوية.",
                "Türkisch": "**Yazım uyarısı:** Lütfen bilgileri kimlik belgenizde yer aldığı gibi Latin harfleriyle girin.",
                "Englisch": "**Script notice:** Please enter the information in Latin characters as shown on your official document."
            }
            return msg.get(sprache, msg["Deutsch"])
        return None

    @staticmethod
    def _pruefe_steuer_id(text: str, sprache: str) -> tuple[str | None, str]:
        nur_ziffern = re.sub(r"[\s\-]+", "", text)
        if not (nur_ziffern.isdigit() and len(nur_ziffern) == 11):
            laenge = len(nur_ziffern)
            msg = {
                "Deutsch": f"**Ungültige Steuer-ID:** Die Steuerliche Identifikationsnummer muss aus genau **11 Ziffern** bestehen (eingegeben: {laenge}).",
                "Arabisch": f"**الرقم الضريبي غير مكتمل:** يجب أن يتكون الرقم الضريبي (Steuer-ID) من **11 رقماً** بالضبط (أدخلت {laenge}).",
                "Türkisch": f"**Geçersiz Vergi Numarası:** Vergi Kimlik Numarası tam olarak **11 rakamdan** oluşmalıdır (girilen: {laenge}).",
                "Englisch": f"**Invalid Tax ID:** The Tax Identification Number must consist of **11 digits** (entered: {laenge})."
            }
            return msg.get(sprache, msg["Deutsch"]), text
        return None, nur_ziffern

    @staticmethod
    def _pruefe_telefonnummer(text: str, sprache: str) -> tuple[str | None, str]:
        nur_ziffern = re.sub(r"\D", "", text)
        hat_unerlaubte_zeichen = not re.match(r"^[\d\s\+\-\/\(\)]+$", text)
        if hat_unerlaubte_zeichen or len(nur_ziffern) < 5:
            msg = {
                "Deutsch": "**Ungültige Telefonnummer:** Bitte geben Sie mindestens 5 Ziffern ohne Buchstaben ein, zum Beispiel `0176 1234567`.",
                "Arabisch": "**رقم الهاتف غير صحيح:** يرجى إدخال 5 أرقام على الأقل بدون حروف، مثال: `0176 1234567`.",
                "Türkisch": "**Geçersiz telefon numarası:** Lütfen harf kullanmadan en az 5 rakam girin, örneğin `0176 1234567`.",
                "Englisch": "**Invalid phone number:** Please enter at least 5 digits without letters, for example `0176 1234567`."
            }
            return msg.get(sprache, msg["Deutsch"]), text
        return None, text

    @staticmethod
    def _ist_datumsfeld(fname: str, frage: str) -> bool:
        return (
            any(w in fname or w in frage for w in ["geburtsdatum", "تاريخ الميلاد", "doğum tarihi", "date of birth"])
            or ("seit" in fname and "seite" not in fname)
            or ("datum" in fname and "ort" not in fname)
            or "tt.mm.jjjj" in frage
            or "dd.mm.yyyy" in frage
        )

    @staticmethod
    def _pruefe_datum(text: str, sprache: str) -> tuple[str | None, str]:
        ist_gueltig = False
        if re.match(r"^\d{1,2}\.\d{1,2}\.\d{4}$", text):
            try:
                geparst = datetime.strptime(text, "%d.%m.%Y")
                ist_gueltig = 1900 <= geparst.year <= 2100
            except ValueError:
                ist_gueltig = False

        if not ist_gueltig:
            msg = {
                "Deutsch": "**Ungültiges Datum:** Bitte geben Sie ein gültiges Kalenderdatum im Format **TT.MM.JJJJ** ein, zum Beispiel `01.01.1990`.",
                "Arabisch": "**التاريخ غير صحيح:** يرجى كتابة تاريخ صحيح بصيغة **TT.MM.JJJJ** مع النقاط، مثال: `01.01.1990`.",
                "Türkisch": "**Geçersiz tarih:** Lütfen geçerli bir tarihi noktalı **GG.AA.YYYY** biçiminde girin, örneğin `01.01.1990`.",
                "Englisch": "**Invalid date:** Please enter a valid calendar date in **DD.MM.YYYY** format, for example `01.01.1990`."
            }
            return msg.get(sprache, msg["Deutsch"]), text
        return None, text

    @staticmethod
    def _pruefe_iban(text: str, sprache: str) -> tuple[str | None, str]:
        iban_clean = re.sub(r"\s+", "", text).upper()
        ist_de_iban = iban_clean.startswith("DE")
        if (ist_de_iban and not re.match(r"^DE\d{20}$", iban_clean)) or (
            not ist_de_iban and not re.match(r"^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$", iban_clean)
        ):
            msg = {
                "Deutsch": f"**Ungültige IBAN:** Eine deutsche IBAN beginnt mit **DE** und umfasst genau **22 Zeichen** (eingegeben: {len(iban_clean)}).",
                "Arabisch": f"**رقم IBAN غير صحيح:** يبدأ رقم الحساب الألماني بـ **DE** ويتكون من **22 خانة** (أدخلت {len(iban_clean)}).",
                "Türkisch": f"**Geçersiz IBAN:** Alman IBAN numarası **DE** ile başlar ve **22 karakterden** oluşur (girilen: {len(iban_clean)}).",
                "Englisch": f"**Invalid IBAN:** A German IBAN starts with **DE** and has **22 characters** (entered: {len(iban_clean)})."
            }
            return msg.get(sprache, msg["Deutsch"]), text
        return None, iban_clean
