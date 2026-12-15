# LLM-gestützter, multimodaler Formularassistent für PDF-Formulare

**Bachelorarbeit (B. Sc.)** · Hochschule Bremen, Fakultät 4 – Elektrotechnik und Informatik, Internationaler Studiengang Medieninformatik (ISMI)  
**Verfasser:** Sudki Koulak (Matrikelnummer: 5240542)  
**Erstprüfer:** Prof. Martin Koplin · **Zweitprüfer:** Prof. Dr. Martin Hering-Bertram

Dieses Repository enthält den vollständigen Prototyp (FastAPI-Backend + Angular-21-Frontend), alle automatisierten Tests sowie die zugehörigen Dokumente und Evaluationsunterlagen der Bachelorarbeit. Die Webanwendung führt Nutzende schrittweise im Chat durch beliebige ausfüllbare deutsche Behörden-PDFs (AcroForms) – begleitet von einer synchronen Live-PDF-Vorschau, vier Oberflächensprachen (Deutsch, Arabisch inkl. Rechts-nach-Links-Layout, Türkisch, Englisch), optionaler Sprachausgabe per Klick sowie einem standardmäßig lokalen Hilfechat über Ollama.

---

## 1. Schnellstart (Inbetriebnahme vom USB-Stick oder Archiv)

> **Wichtig beim Start vom USB-Stick:** Kopieren Sie den gesamten Projektordner zuerst auf die lokale Festplatte (z. B. `C:\mein-formular-projekt` oder `~/mein-formular-projekt`). Das Erstellen von `venv` und `node_modules` direkt auf einem USB-Stick ist sehr langsam und kann auf manchen Systemen zu Pfad- oder Rechtefehlern führen.

### Schritt 1: Voraussetzungen installieren

Installieren Sie die folgende kostenlose Software, falls sie auf Ihrem Rechner noch nicht vorhanden ist:

| Software | Mindestversion (getestet) | Zweck | Download |
| --- | --- | --- | --- |
| **Python** | 3.11+ (getestet: `3.13.4`) | FastAPI-Backend & PDF-Verarbeitung | https://www.python.org/downloads/ *(unter Windows beim Setup unbedingt **„Add python.exe to PATH“** aktivieren)* |
| **Node.js (LTS)** | 20+ inkl. `npm` | Angular-21-Frontend & Tests | https://nodejs.org/ |
| **Ollama** *(optional, empfohlen)* | aktuell (`llama3.1:8b`) | Lokaler Hilfechat ohne Cloud-Datenabfluss | https://ollama.com/download |

Zusätzlich wird eine **Internetverbindung** benötigt für:
- die einmalige Strukturanalyse des **leeren** PDF-Formulars über die Google Gemini API,
- die optionale neuronale Sprachausgabe (Edge Neural TTS) sowie den optionalen Cloud-Hilfemodus.

Prüfen Sie kurz in einem Terminal, ob Python und Node verfügbar sind:

```bash
python --version
node --version
npm --version
```

---

### Schritt 2: Google Gemini API-Key erstellen und eintragen

Aus Sicherheitsgründen liegt diesem Abgabepaket **kein** persönlicher API-Key bei. Sie können in etwa einer Minute einen eigenen kostenlosen Key erstellen:

1. Öffnen Sie **Google AI Studio**: https://aistudio.google.com/apikey
2. Melden Sie sich mit einem Google-Konto an und klicken Sie auf **„Create API key“** (API-Schlüssel erstellen).
3. Kopieren Sie den erzeugten Schlüssel (beginnt mit `AIza...`).
4. Kopieren Sie die Vorlagendatei `backend/.env.example` als neue Datei `backend/.env`:
   - **Windows (PowerShell):**
     ```powershell
     Copy-Item backend\.env.example backend\.env
     ```
   - **macOS / Linux:**
     ```bash
     cp backend/.env.example backend/.env
     ```
5. Öffnen Sie `backend/.env` in einem Texteditor und ersetzen Sie den Platzhalter durch Ihren API-Key:
   ```env
   GOOGLE_API_KEY=AIza...IhrEigenerSchluessel...
   ```

#### Überblick über alle Konfigurationsvariablen in `backend/.env`

| Variable | Standardwert | Bedeutung |
| --- | --- | --- |
| `GOOGLE_API_KEY` | *(Pflicht)* | API-Schlüssel für Google Gemini (einmalige Analyse leerer Formulare & optionaler Cloud-Hilfechat) |
| `GEMINI_MODEL` | `gemini-3.8-flash` | Primäres Gemini-Modell; bei Ausfall oder Rate-Limit greift automatisch eine 5-stufige Fallback-Kette (`config.py`) |
| `FRONTEND_ORIGINS` | `http://localhost:4200` | Erlaubte CORS-Origins (kommagetrennt) |
| `OLLAMA_URL` | `http://localhost:11434/api/generate` | Lokaler Ollama-Endpunkt für den datensparsamen Hilfechat |
| `OLLAMA_MODEL` | `llama3.1:8b` | Lokales Sprachmodell in Ollama |
| `MAX_UPLOAD_SIZE_MB` | `20` | Maximale PDF-Dateigröße beim Upload (in MB) |
| `SESSION_TTL_SECONDS` | `7200` | Automatische RAM-Löschfrist nach Inaktivität (Standard: 2 Stunden) |
| `TTS_CACHE_MAX_ITEMS` | `100` | Maximalzahl zwischengespeicherter Audio-Antworten im Arbeitsspeicher |

---

### Schritt 3: Backend installieren und starten (Terminal 1)

Wechseln Sie in den Ordner `backend/`, legen Sie eine virtuelle Python-Umgebung an, installieren Sie die Abhängigkeiten und starten Sie den FastAPI-Server:

**Windows (PowerShell):**
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
*(Falls PowerShell das Skript blockiert, einmalig `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` ausführen und erneut aktivieren.)*

**macOS / Linux:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Der Server läuft danach unter `http://localhost:8000`. Die interaktive API-Dokumentation erreichen Sie unter `http://localhost:8000/docs`.

---

### Schritt 4: Lokalen Hilfechat über Ollama einrichten *(optional, empfohlen)*

Der Hilfechat („Fragen?“) nutzt aus Datenschutzgründen standardmäßig das lokale Modell `llama3.1:8b` über Ollama:

```bash
ollama pull llama3.1:8b
ollama serve
```
*(Unter Windows läuft der Ollama-Dienst nach der Installation meist bereits automatisch im Hintergrund.)*

> **Hinweis ohne Ollama:** Falls auf dem Testrechner kein Ollama installiert oder nicht genügend Arbeitsspeicher (~6 GB frei) vorhanden ist, startet und funktioniert die gesamte Anwendung trotzdem uneingeschränkt. Im Hilfechat können Sie in diesem Fall direkt per Klick auf den **Cloud-Modus (Google Gemini)** umschalten.

---

### Schritt 5: Frontend installieren und starten (Terminal 2)

Öffnen Sie ein **zweites Terminal** im Projekt-Hauptverzeichnis:

```bash
cd frontend
npm install
npm start
```

Sobald Angular den Entwicklungsserver fertig gebaut hat, öffnen Sie im Browser:

**http://localhost:4200**

---

### Schritt 6: Erster Funktionstest mit den beiliegenden Behördenformularen

Im Ordner `dateien/Antraege/` liegen vier offizielle, ausfüllbare Behörden-PDFs bereit:
- `Kindergeldantrag KG1.pdf` (primäres Referenz- und Evaluationsszenario, 5 Seiten)
- `Anlage Kind.pdf`
- `Anlage KDU.pdf` (inkl. Optionsfeldern / RadioButtons)
- `Änderungsmitteilung ALG.pdf`

1. Wählen Sie auf der Startseite eine Sprache (`Deutsch`, `العربية`, `Türkçe` oder `English`) und optional Hell-/Dunkelmodus.
2. Laden Sie eines der PDFs hoch (die einmalige Strukturanalyse des leeren Formulars dauert je nach Umfang ca. 8–15 Sekunden; wiederholte Uploads derselben Datei kommen aus dem RAM-Cache).
3. Beantworten Sie die Fragen im linken Chat und beobachten Sie die synchrone PDF-Vorschau rechts (roter Rahmen = aktives Feld; dunkelgrüner gestrichelter Rahmen = gespeicherte Korrektur).
4. Klicken Sie unter einer Frage auf **„Fragen?“**, um den kontextbezogenen Hilfechat zu testen, oder auf das Lautsprecher-Symbol für die optionale Sprachausgabe.
5. Laden Sie am Ende das vollständig ausgefüllte PDF herunter (ohne farbige Hilfsrahmen und mit entfernter XFA-Schicht für zuverlässige Anzeige in Browser-Viewern und Adobe Acrobat Reader).

---

## 2. Architektur und Datenschutzkonzept (Privacy by Design)

Das System setzt eine **zweistufige hybride Architektur** um:

1. **Einmalige Cloud-Strukturanalyse (nur leeres Formular):** Beim Upload liest `PyMuPDF` alle AcroForm-Felder im Arbeitsspeicher aus, fasst geteilte Zeichenkästchen (z. B. 11-stellige Steuer-ID) zusammen und sendet ausschließlich die Struktur des *leeren* Vordrucks ohne personenbezogene Daten an Google Gemini Flash. Zurück kommt ein strukturiertes JSON (Fragen, Abschnittshinweise, Auswahlgruppen, Tabellenblöcke, Sprungregeln).
2. **Lokale, deterministische Dialogsteuerung & PDF-Befüllung:** Alle persönlichen Eingaben bleiben im lokalen flüchtigen Arbeitsspeicher (RAM) des FastAPI-Backends, werden deterministisch validiert (Datum, Steuer-ID, IBAN, Telefonnummer, lateinische Schriftzeichen) und direkt im RAM in das PDF geschrieben. Es gibt keine Datenbank und keine bewusste Ablage von Nutzereingaben auf dem Datenträger.
3. **Automatische und manuelle Löschung:** Sitzungen verfallen automatisch nach zwei Stunden Inaktivität (sichtbarer Zweistundenzähler in der Kopfleiste) oder sofort über `DELETE /api/session/{session_id}` bzw. „Neues Formular“.
4. **Datensparsamer Hilfechat & TTS:** Der Hilfechat startet standardmäßig lokal über Ollama (`llama3.1:8b`) mit deaktivierter externer Sprachausgabe und getrennten Gesprächsverläufen gegenüber dem optionalen Cloud-Modus. Im Cloud-Modus werden keine gespeicherten Formularantworten übertragen und ein viersprachiger Hinweis warnt vor der Eingabe persönlicher Daten.
5. **Barrierearme Gestaltung (Nach-Evaluations-Iteration):** Alle zentralen Kontraste im Hell- und Dunkelmodus erfüllen die WCAG-2.2-Anforderungen (1.4.3 ≥ 4,5:1 für Text/Zähler/Pflichtstern, 1.4.11 ≥ 3,0:1 für PDF-Rahmen). Der Korrekturrahmen kombiniert Dunkelgrün (`#15803D`) mit einer gestrichelten Kontur (`[4 2]`) als zweite, nicht-farbliche Kodierung (WCAG 1.4.1).

---

## 3. Projekt- und Ordnerstruktur

```text
mein-formular-projekt/
├── README.md                          # Diese zentrale Dokumentation und Startanleitung
├── .gitignore                         # Ausschlussregeln (u. a. .env, venv, node_modules)
├── backend/                           # Python-FastAPI-Backend (Python 3.13.4)
│   ├── .env.example                   # Konfigurationsvorlage (als .env kopieren)
│   ├── requirements.txt               # Python-Abhängigkeiten
│   ├── app/
│   │   ├── main.py                    # FastAPI-App & CORS-Konfiguration
│   │   ├── api/routes.py              # 8 REST-Endpunkte (/api/...)
│   │   ├── core/
│   │   │   ├── config.py              # Umgebungsvariablen, Gemini-HTTP-Client & Fallback-Kette
│   │   │   └── state.py               # Flüchtiger RAM-Sitzungsspeicher mit Inaktivitätsfrist
│   │   ├── schemas/chat_schemas.py    # Pydantic-Request-Modelle
│   │   ├── services/                  # Fachdienste
│   │   │   ├── session_service.py     # Sitzungslebenszyklus, Upload, Fokus & Export
│   │   │   ├── ai_service.py          # Einmalige Strukturanalyse & SHA-256-RAM-Cache
│   │   │   ├── form_logic_service.py  # Deterministische Dialogsteuerung
│   │   │   ├── pdf_service.py         # Live-Vorschau, Fokus-/Korrekturrahmen & XFA-Bereinigung
│   │   │   ├── help_service.py        # Kontextbezogener Hilfechat (Ollama lokal / Gemini Cloud)
│   │   │   └── tts_service.py         # Optionale neuronale Sprachausgabe (Edge Neural TTS)
│   │   └── utils/                     # Spezialisierte Hilfsmodule
│   │       ├── pdf_field_extractor.py # Geometrische Feldextraktion & RadioButton-Tokens (xref)
│   │       ├── field_grouper.py       # Kästchengruppierung & zifferngenaues Zurückschreiben
│   │       ├── ai_prompt_builder.py   # Index-Zuordnung & behördenneutrale Hinweisextraktion
│   │       ├── ai_response_mapper.py  # Fehlertolerantes JSON-Parsing & Whitelist-Mapping
│   │       ├── form_structure_builder.py # Pflichtfelder, Behördenfilter & Unterschriftswahl
│   │       ├── choice_group_builder.py   # Aufbau von Checkbox-/RadioButton-Gruppen
│   │       ├── choice_group_handler.py   # Verarbeitung von Auswahl-Tokens & Detailfeldern
│   │       ├── table_block_handler.py    # Mehrzeilige Tabellenblöcke (z. B. Kinderzeilen)
│   │       ├── jump_rule_extractor.py    # Extraktion gedruckter Sprungverweise aus dem PDF
│   │       ├── skip_rule_engine.py       # Bedingtes Überspringen & Wiederöffnen von Feldern
│   │       └── field_validator.py        # Lokale Validierung (Steuer-ID, IBAN, Datum, Schrift)
│   └── tests/
│       └── test_core_logic.py         # 18 automatisierte Backend-Modultests (unittest)
├── frontend/                          # Angular-21-Frontend (TypeScript 5.9, RxJS 7.8, Vitest)
│   ├── package.json                   # npm-Skripte & Abhängigkeiten
│   └── src/
│       ├── styles.css                 # Globale Design-Tokens (Hell-/Dunkelmodus, WCAG 2.2)
│       ├── environments/environment.ts# Backend-Basis-URL (http://localhost:8000/api)
│       └── app/
│           ├── app.ts / .html / .css  # Wurzelkomponente & Split-Screen (40:60 / mobil < 900px)
│           ├── app.spec.ts            # 11 automatisierte Frontend-Komponententests (Vitest)
│           ├── ui-translations.ts     # Zentrale Oberflächentexte (DE, AR, TR, EN)
│           ├── models/                # TypeScript-Datenmodelle (Chat & Formular)
│           ├── services/              # ApiService & SpeechService
│           └── components/            # 6 Teilkomponenten (navbar, welcome-dialog, start-dialog,
│                                      # chat, mini-chat, pdf-editor)
└── dateien/                           # Ausarbeitung, Testformulare, Grafiken & Evaluationsdaten
    ├── Bachelorarbeit-ISMI-Sudki_Koulak.pdf  # Finale Bachelorarbeit (PDF)
    ├── Bachelorarbeit-ISMI-Sudki_Koulak.odt  # Finale Bachelorarbeit (ODT)
    ├── Expose_Bachelorarbeit_final (Sudki Koulak).pdf
    ├── Antraege/                      # 4 offizielle Testformulare (KG1, Anlage Kind, KDU, ALG)
    ├── diagram/                       # Architektur-, Use-Case-, Sequenz- & Auswertungsdiagramme
    ├── System-fotos/                  # Originale Bildschirmfotos der Desktop- & Mobilansicht
    └── Testing/                       # Vollständige Evaluations- & Testunterlagen (P1 bis P8)
```

---

## 4. REST-API im Überblick

| Methode & Pfad | Aufgabe |
| --- | --- |
| `POST /api/upload` | PDF-Upload (max. 20 MB), Feldextraktion, einmalige Gemini-Analyse des leeren Formulars, erste Frage & Vorschau |
| `POST /api/chat` | Antwort lokal prüfen, im RAM in das PDF schreiben, Sprungregeln anwenden und nächste Frage ermitteln |
| `PUT /api/update-field` | Nachträgliche Korrektur einer Antwort inkl. Neuauswertung abhängiger Folgefelder und grünem Rahmen |
| `POST /api/focus-field` | Aktives Zielfeld und Seitensprung in der Live-Vorschau synchronisieren |
| `POST /api/help` | Verständnisfrage zum aktuellen Feld beantworten (Standard: Ollama lokal; optional: Gemini Cloud) |
| `GET /api/tts` | Optionale neuronale Sprachausgabe (MP3-Stream) per Klick über Edge Neural TTS |
| `GET /api/download/{session_id}` | Sauberes ausgefülltes PDF ohne Hilfsrahmen und ohne XFA-Schicht herunterladen |
| `DELETE /api/session/{session_id}` | Sitzung und alle gespeicherten Eingaben sofort aus dem Arbeitsspeicher entfernen |

---

## 5. Automatisierte Tests und Build ausführen

### Backend-Tests (18 Modultests)

Im Ordner `backend/` bei aktivierter virtueller Umgebung:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

### Frontend-Tests (11 Komponententests unter Vitest) & Produktions-Build

Im Ordner `frontend/`:

```bash
npm test -- --watch=false
npm run build
```

---

## 6. Häufige Probleme und Lösungen (Troubleshooting)

- **`RuntimeError: Die Umgebungsvariable GOOGLE_API_KEY fehlt`**  
  Die Datei `backend/.env` existiert nicht oder `GOOGLE_API_KEY` ist leer. Kopieren Sie `backend/.env.example` nach `backend/.env` und tragen Sie Ihren Google-AI-Studio-Key ein.
- **PowerShell blockiert `.\venv\Scripts\Activate.ps1`**  
  Führen Sie im selben PowerShell-Fenster `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` aus und aktivieren Sie die Umgebung erneut.
- **Hilfechat meldet „Das lokale Modell über Ollama ist derzeit nicht erreichbar“**  
  Prüfen Sie, ob Ollama läuft (`ollama serve`) und das Modell geladen ist (`ollama pull llama3.1:8b`). Alternativ können Sie im Hilfechat direkt auf **Cloud (Gemini)** umschalten.
- **Port `8000` oder `4200` ist bereits belegt**  
  Beenden Sie laufende Prozesse auf dem Port oder starten Sie das Backend auf einem anderen Port (dann die URL in `frontend/src/environments/environment.ts` entsprechend anpassen).
- **Ein hochgeladenes PDF wird sofort mit Hinweis abgewiesen**  
  Reine Bild-Scans oder dynamische XFA-Formulare enthalten keine ausfüllbaren AcroForm-Felder und werden bewusst lokal ohne Cloud-Aufruf in allen vier Sprachen abgewiesen. Testen Sie stattdessen die ausfüllbaren Behördenvordrucke aus `dateien/Antraege/`.
