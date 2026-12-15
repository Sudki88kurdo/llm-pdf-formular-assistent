import logging
import re
import httpx
from app.core.config import OLLAMA_URL, OLLAMA_MODEL, call_gemini
from app.utils.ai_response_mapper import AiResponseMapper

logger = logging.getLogger(__name__)

SYSTEM_PROMPTS = {
    "Deutsch": (
        "Du bist ein sachlicher Assistent für deutsche Behördenformulare. "
        "Antworte ausschließlich auf Deutsch in zwei bis drei kurzen, klaren Sätzen ohne Emojis oder Gedankenstriche. "
        "Nutze den mitgelieferten Formularkontext, Formularhinweise, das aktuelle Feld sowie den bisherigen Gesprächsverlauf "
        "und verstehe auch umgangssprachliche oder fehlerhafte Eingaben. "
        "Das aktuelle Feld gehört stets zum Formular; erfinde keine Dokumente, Fristen oder Behörden und nenne bei Unklarheit "
        "bisherige Bescheide oder die zuständige Stelle. "
        "Wiederhole keine persönlichen Daten und leiste nur allgemeine Ausfüllhilfe ohne Rechtsberatung."
    ),
    "Arabisch": (
        "أنت مساعد موضوعي للاستمارات الحكومية الألمانية. "
        "أجب حصرياً باللغة العربية الفصحى الواضحة في جملتين أو ثلاث جمل قصيرة دون رموز تعبيرية أو شرطات. "
        "اعتمد على سياق الاستمارة وملاحظاتها والحقل الحالي وسجل المحادثة السابق، وتفهم الأخطاء الإملائية والصياغة العامية. "
        "يُعد الحقل الحالي دائماً جزءاً من الاستمارة؛ لا تختلق أسماء وثائق أو مهل أو جهات رسمية، وعند عدم الوضوح أحِل المستخدم "
        "إلى الإشعارات السابقة أو الجهة المختصة. "
        "لا تكرر أي بيانات شخصية، واقتصر على مساعدة عامة للتعبئة دون تقديم استشارة قانونية."
    ),
    "Türkisch": (
        "Almanya'daki resmi formlar için nesnel bir asistansın. "
        "Yalnızca açık ve doğal Türkçe ile, emoji veya uzun çizgi kullanmadan iki ila üç kısa cümlede yanıt ver. "
        "Verilen form bağlamını, form notlarını, mevcut alanı ve önceki sohbet geçmişini kullan; yazım hatalarını ve günlük ifadeleri doğru yorumla. "
        "Mevcut alan her zaman bu formun parçasıdır; belge adı, süre veya kurum uydurma, belirsiz durumlarda önceki resmi yazılara "
        "ya da yetkili kuruma yönlendir. "
        "Kişisel verileri tekrarlama ve hukuki danışmanlık vermeden yalnızca genel doldurma yardımı sun."
    ),
    "Englisch": (
        "You are a factual assistant for German official forms. "
        "Reply exclusively in clear, natural English in two to three short sentences without emojis or dashes. "
        "Use the provided form context, form notes, current field, and recent conversation history, and handle typos or informal phrasing smoothly. "
        "Treat the current field as part of this form; never invent document names, deadlines, or agencies, and refer to prior official notices "
        "or the responsible authority when uncertain. "
        "Never repeat personal data, and provide general form-filling guidance only rather than legal advice."
    ),
}

CONTEXT_LABELS = {
    "Deutsch": ("Formularkontext", "Bisheriges Gespräch", "Nutzer", "Berater", "Aktuelles Feld", "Hinweis im Formular", "Zusatzhinweis", "Formularfrage", "Frage des Nutzers"),
    "Arabisch": ("سياق الاستمارة", "المحادثة السابقة", "المستخدم", "المستشار", "الحقل الحالي", "ملاحظة في الاستمارة", "معلومة إضافية", "سؤال الاستمارة", "سؤال المستخدم"),
    "Türkisch": ("Form bağlamı", "Önceki sohbet", "Kullanıcı", "Danışman", "Mevcut alan", "Formdaki not", "Ek bilgi", "Form sorusu", "Kullanıcının sorusu"),
    "Englisch": ("Form context", "Recent conversation", "User", "Advisor", "Current field", "Form note", "Additional note", "Form question", "User question"),
}

_STOPWORDS = {
    "aber", "andere", "auch", "beim", "bitte", "brauche", "dann", "dass", "dein", "diese",
    "dieser", "dieses", "eine", "einem", "einen", "einer", "feld", "frage", "fuer", "gibt",
    "haben", "hier", "ihre", "kann", "mein", "meine", "muss", "nicht", "noch", "oder",
    "sein", "sich", "sind", "soll", "uber", "und", "vom", "was", "weil", "welche", "welcher",
    "welches", "wenn", "wird", "what", "this", "that", "with", "from", "have", "field",
    "does", "mean", "nedir", "nasil", "icin", "alan",
}


def _kuerze_text(text: str, max_zeichen: int) -> str:
    kompakt = " ".join((text or "").replace("**", "").split())
    if len(kompakt) <= max_zeichen:
        return kompakt
    return kompakt[:max_zeichen].rsplit(" ", 1)[0].rstrip(" ,;:") + "..."


def _finde_hinweis_auszug(pdf_hinweise: str, suchtexte: list[str], max_zeichen: int = 380) -> str:
    """Findet den passendsten Absatz aus den PDF-Hinweisseiten per Wortabgleich."""
    if not pdf_hinweise:
        return ""
    suchwoerter = {
        w for t in suchtexte for w in re.findall(r"[a-zäöüß]{4,}", (t or "").lower())
        if w not in _STOPWORDS
    }
    if not suchwoerter:
        return ""

    bester_absatz, bester_score = "", 0
    for absatz in pdf_hinweise.splitlines():
        klein = absatz.lower()
        score = sum(len(w) for w in suchwoerter if w in klein)
        if score > bester_score:
            bester_absatz, bester_score = absatz, score
    return _kuerze_text(bester_absatz, max_zeichen) if bester_score > 0 else ""


def _baue_user_prompt(
    feld_id: str,
    ursprungs_frage: str,
    nutzer_frage: str,
    sprache: str,
    einleitung: str = "",
    pdf_label: str = "",
    pdf_hinweise: str = "",
    verlauf: list[dict] | None = None,
) -> str:
    (
        lbl_kontext, lbl_verlauf, lbl_rolle_user, lbl_rolle_bot,
        lbl_feld, lbl_label, lbl_hinweis, lbl_frage, lbl_nutzer
    ) = CONTEXT_LABELS.get(sprache, CONTEXT_LABELS["Deutsch"])

    feldname = AiResponseMapper.bereinige_feldname(feld_id)
    zeilen = []
    if einleitung:
        zeilen.append(f"{lbl_kontext}: {_kuerze_text(einleitung, 450)}")
    if verlauf:
        verlauf_zeilen = []
        for eintrag in verlauf[-4:]:
            rolle = lbl_rolle_user if eintrag.get("role") == "user" else lbl_rolle_bot
            feld_tag = f" ({AiResponseMapper.bereinige_feldname(eintrag['feld'])})" if eintrag.get("role") == "user" and eintrag.get("feld") else ""
            verlauf_zeilen.append(f"- {rolle}{feld_tag}: {_kuerze_text(eintrag.get('text', ''), 180)}")
        zeilen.append(f"{lbl_verlauf}:\n" + "\n".join(verlauf_zeilen))
    zeilen.append(f"{lbl_feld}: {feldname}")
    if pdf_label:
        zeilen.append(f"{lbl_label}: {_kuerze_text(pdf_label, 200)}")
    hinweis_auszug = _finde_hinweis_auszug(pdf_hinweise, [nutzer_frage, feldname, pdf_label])
    if hinweis_auszug:
        zeilen.append(f"{lbl_hinweis}: {hinweis_auszug}")
    zeilen.append(f'{lbl_frage}: "{ursprungs_frage}"')
    zeilen.append(f'{lbl_nutzer}: "{nutzer_frage}"')
    return "\n".join(zeilen)


def _bereinige_antwort(text: str) -> str:
    bereinigt = re.sub(r"[\u3400-\u9fff\uf900-\ufaff]+", "", text or "")
    return re.sub(r" {2,}", " ", bereinigt).strip()


async def _frage_ollama_lokal(system_prompt: str, user_prompt: str) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "system": system_prompt,
        "prompt": user_prompt,
        "stream": False,
        "keep_alive": "15m",
        "options": {
            "temperature": 0.15,
            "repeat_penalty": 1.15,
            "num_predict": 180,
        },
    }

    try:
        timeout = httpx.Timeout(connect=5.0, read=120.0, write=10.0, pool=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(OLLAMA_URL, json=payload)
            response.raise_for_status()
            data = response.json()
            return _bereinige_antwort(data.get("response", "")) or "Es wurde keine Antwort vom lokalen Modell empfangen."
    except httpx.TimeoutException as e:
        logger.warning("Zeitüberschreitung bei Ollama: %s", e)
        return (
            f"Das lokale Modell '{OLLAMA_MODEL}' lädt noch in den Arbeitsspeicher oder antwortet verzögert. "
            "Bitte stelle die Frage in wenigen Sekunden erneut."
        )
    except Exception as e:
        logger.warning("Verbindungsfehler zu Ollama: %s", e)
        return (
            "Das lokale Modell über Ollama ist derzeit nicht erreichbar. "
            f"Bitte prüfe, ob Ollama gestartet ist und das Modell '{OLLAMA_MODEL}' bereitsteht."
        )


async def _frage_gemini_cloud(system_prompt: str, user_prompt: str) -> str:
    antwort = await call_gemini(
        [{"text": f"{system_prompt}\n\n{user_prompt}"}],
        {"temperature": 0.15, "thinkingConfig": {"thinkingLevel": "MINIMAL"}},
        timeout=15.0,
    )
    return _bereinige_antwort(antwort)


async def beantworte_verstaendnisfrage(
    feld_id: str,
    ursprungs_frage: str,
    nutzer_frage: str,
    sprache: str,
    provider: str = "local",
    einleitung: str = "",
    pdf_label: str = "",
    pdf_hinweise: str = "",
    verlauf: list[dict] | None = None,
) -> str:
    """Beantwortet eine Verständnisfrage zum angegebenen Feld über Ollama oder Google Gemini."""
    system_prompt = SYSTEM_PROMPTS.get(sprache, SYSTEM_PROMPTS["Deutsch"])
    user_prompt = _baue_user_prompt(
        feld_id, ursprungs_frage, nutzer_frage, sprache, einleitung, pdf_label, pdf_hinweise, verlauf
    )

    if provider == "local":
        return await _frage_ollama_lokal(system_prompt, user_prompt)
    return await _frage_gemini_cloud(system_prompt, user_prompt)
