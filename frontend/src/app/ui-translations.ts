import { Language } from './models/form.model';

export interface UiTranslation {
    appTitle: string;
    themeLightTitle: string;
    themeDarkTitle: string;
    guideBtn: string;
    restartBtn: string;
    downloadReadyBtn: string;
    downloadIncompleteBtn: string;
    sessionTimerHover: string;
    sessionTimerExpired: string;
    modalTitle: string;
    modalSubtitle: string;
    step1Title: string;
    step1Text: string;
    step2Title: string;
    step2Text: string;
    step3Title: string;
    step3Text: string;
    step4Title: string;
    step4Text: string;
    step5Title: string;
    step5Text: string;
    step6Title: string;
    step6Text: string;
    privacyNotice: string;
    modalCloseBtn: string;

    welcomeTitle: string;
    welcomeIntro: string;
    welcomeGoal1: string;
    welcomeGoal2: string;
    welcomeGoal3: string;
    welcomeAiNotice: string;
    welcomeContinueBtn: string;

    startDialogTitle: string;
    startDialogSubtitle: string;
    startTipRequired: string;
    startTipSkip: string;
    startTipPdfEdit: string;
    startTipHelpTts: string;
    startDialogGuideHint: string;
    startDialogOpenGuideBtn: string;
    startDialogAnalyzing: string;
    startDialogReady: string;
    startDialogContinueBtn: string;

    configTitle: string;
    configSubtitle: string;
    selectFileLabel: string;
    selectPdfPrompt: string;
    dragDropHint: string;
    fileSizeLabel: string;
    chooseFileBtn: string;
    selectLangLabel: string;
    startBtn: string;
    noFilePlaceholder: string;
    pdfWaitPlaceholder: string;

    loading: string;
    thinking: string;
    error: string;
    connError: string;
    downloadError: string;
    editErrorGeneric: string;
    skipped: string;
    inputPlaceholder: string;
    completedInputPlaceholder: string;
    helpOpenInputPlaceholder: string;
    skipBtn: string;
    editTooltip: string;
    askAboutFieldBtn: string;
    closeBtn: string;
    confirmSelectionBtn: string;
    helpTooltip: string;
    ttsTooltip: string;
    miniTitle: string;
    localBtn: string;
    cloudBtn: string;
    localHint: string;
    cloudHint: string;
    emptyHint: string;
    miniInputPlaceholder: string;
    askBtn: string;
    miniLoadingLocal: string;
    miniLoadingCloud: string;
    miniError: string;
    listenBtn: string;
    stopBtn: string;

    mobileTabChat: string;
    mobileTabPdf: string;
    mobilePdfOpenBtn: string;
}

export const UI_TRANSLATIONS: Record<Language, UiTranslation> = {
    Deutsch: {
        appTitle: 'AI Formular-Assistent',
        themeLightTitle: 'Helles Design aktivieren',
        themeDarkTitle: 'Dunkles Design aktivieren',
        guideBtn: 'Anleitung',
        restartBtn: 'Neu starten',
        downloadReadyBtn: 'PDF herunterladen',
        downloadIncompleteBtn: 'PDF unvollständig',
        sessionTimerHover: 'Deine Sitzung endet bei Inaktivität in {time}. Ohne vorherigen Download werden deine bisherigen Eingaben danach automatisch gelöscht.',
        sessionTimerExpired: 'Deine Sitzung ist nach 2 Stunden ohne Aktivität abgelaufen. Deine Eingaben wurden zum Datenschutz gelöscht, bitte starte das Formular neu.',
        modalTitle: 'Anleitung zur Nutzung',
        modalSubtitle: 'Kurze Übersicht zu den wichtigsten Funktionen beim Ausfüllen.',
        step1Title: '1. Formular und Sprache wählen',
        step1Text: 'Wähle auf der Startseite dein ausfüllbares PDF aus und prüfe die Dokumentvorschau auf der rechten Seite. Anschließend legst du die gewünschte Sprache fest und startest die Analyse über <strong>„Starten und analysieren“</strong>.',
        step2Title: '2. Pflichtfelder (*) und Eingabeformate',
        step2Text: 'Der Assistent stellt dir alle Fragen nacheinander im Chat. <strong>Pflichtfelder</strong> sind mit einem roten <span class="text-danger-bold">*</span> gekennzeichnet. Bitte trage alle Angaben in <strong>lateinischer Schrift</strong> genau wie in deinen Ausweisdokumenten ein. Formate wie Datum (<code>TT.MM.JJJJ</code>), die 11-stellige Steuer-ID oder die IBAN (<code>DE...</code>) werden direkt geprüft. Freiwillige Felder kannst du über <strong>„Überspringen“</strong> auslassen.',
        step3Title: '3. Auswahlfelder und Tabellen',
        step3Text: 'Ankreuzfelder erscheinen als klickbare Schaltflächen unter der Frage. Bei einer <strong>Einfachauswahl</strong> genügt ein Klick zur Übernahme. Bei einer <strong>Mehrfachauswahl</strong> markierst du die zutreffenden Optionen und bestätigst danach deine Auswahl. Wiederholende Tabellenzeilen steuerst du über eine kurze Abfrage mit <strong>Ja</strong> oder <strong>Nein</strong>.',
        step4Title: '4. Vorschau und nachträgliche Korrektur',
        step4Text: 'Auf der rechten Seite siehst du jederzeit den aktuellen Stand deines Dokuments. Das aktive Feld ist dort <span class="text-danger-bold">rot markiert</span>. Zum Korrigieren klickst du im Chat auf deine blaue Antwortblase und speicherst den neuen Wert. Geänderte Felder werden in der Vorschau <span class="text-success-bold">grün hervorgehoben</span> und abhängige Folgefragen passen sich automatisch an.',
        step5Title: '5. Sprachausgabe und Begriffserklärung',
        step5Text: 'Über das Lautsprechersymbol neben einer Frage kannst du dir den Text vorlesen lassen. Wenn ein Begriff aus dem Formular unklar ist, öffnest du über <strong>„Fragen?“</strong> das Hilfefenster. Dort wählst du zwischen der lokalen Verarbeitung über <strong>Ollama</strong> auf deinem Gerät und der Verarbeitung über <strong>Google Gemini</strong>. Rückfragen im Hilfefenster werden nicht in das PDF eingetragen.',
        step6Title: '6. Abschluss und Sitzungsverwaltung',
        step6Text: 'Die Anzeige oberhalb des Chats informiert dich laufend über deinen Bearbeitungsstand. Sobald alle Fragen beantwortet sind, speicherst du das fertige Dokument ohne Markierungsrahmen über <strong>„PDF herunterladen“</strong>. Über <strong>„Neu starten“</strong> beendest du die aktuelle Sitzung und leerst alle gespeicherten Eingaben sofort.',
        privacyNotice: '<strong>Hinweis zum Datenschutz (Privacy by Design):</strong> Für die Strukturanalyse wird ausschließlich das leere Formular ausgewertet. Deine persönlichen Antworten verbleiben im lokalen Arbeitsspeicher, werden direkt in das PDF geschrieben und bei Sitzungsende automatisch entfernt.',
        modalCloseBtn: 'Schließen',

        welcomeTitle: 'Willkommen beim AI Formular-Assistenten',
        welcomeIntro: 'Diese Anwendung unterstützt dich dabei, amtliche PDF-Formulare strukturiert und verständlich am Bildschirm auszufüllen.',
        welcomeGoal1: '<strong>Geführter Dialog:</strong> Statt unübersichtlicher Formularseiten beantwortest du im Chat jeweils eine klar formulierte Frage nach der anderen.',
        welcomeGoal2: '<strong>Mehrsprachige Unterstützung:</strong> Die Oberfläche bietet vier Sprachen sowie eine Vorlesefunktion und verständliche Erklärungen zu Fachbegriffen.',
        welcomeGoal3: '<strong>Direkte Dokumentvorschau:</strong> Deine Eingaben werden formal geprüft, sofort in das Formular übertragen und bleiben jederzeit korrigierbar.',
        welcomeAiNotice: '<strong>Einsatz von KI und Datenschutz:</strong> Künstliche Intelligenz wird ausschließlich genutzt, um die Struktur des <strong>leeren Formulars</strong> zu erfassen und passende Fragen abzuleiten. Deine persönlichen Angaben bleiben privat auf deinem Gerät und werden lokal in das PDF geschrieben.',
        welcomeContinueBtn: 'Weiter zum Start',

        startDialogTitle: 'Hinweise vor dem Ausfüllen',
        startDialogSubtitle: 'Wichtige Punkte für das Ausfüllen:',
        startTipRequired: '<span class="text-danger-bold">* Pflichtfelder:</span> Bitte trage alle Angaben in lateinischer Schrift genau wie in deinen Ausweisdokumenten ein.',
        startTipSkip: '<strong>Optionale Angaben:</strong> Freiwillige Felder kannst du jederzeit über die Schaltfläche „Überspringen“ auslassen.',
        startTipPdfEdit: '<strong>Antworten korrigieren:</strong> Klicke im Chat auf eine frühere Antwort, um den eingetragenen Wert nachträglich zu ändern.',
        startTipHelpTts: '<strong>Vorlesen und Hilfe:</strong> Nutze das Lautsprechersymbol zum Anhören oder klicke bei unklaren Begriffen auf „Fragen?“.',
        startDialogGuideHint: 'Eine vollständige Beschreibung aller Funktionen findest du oben unter <strong>„Anleitung“</strong>.',
        startDialogOpenGuideBtn: 'Anleitung öffnen',
        startDialogAnalyzing: 'Das Formular wird gerade im Hintergrund analysiert...',
        startDialogReady: 'Die Analyse ist abgeschlossen. Du kannst jetzt mit dem Ausfüllen beginnen.',
        startDialogContinueBtn: 'Ausfüllen starten',

        configTitle: 'Formular einrichten',
        configSubtitle: 'Wähle dein PDF-Dokument und die gewünschte Sprache für die Bearbeitung aus.',
        selectFileLabel: 'Datei auswählen',
        selectPdfPrompt: 'PDF-Datei auswählen',
        dragDropHint: 'Klicken oder Datei in dieses Feld ziehen',
        fileSizeLabel: 'Dateigröße',
        chooseFileBtn: 'Durchsuchen',
        selectLangLabel: 'Sprache wählen',
        startBtn: 'Starten und analysieren',
        noFilePlaceholder: 'Nach der Dateiauswahl erscheint hier die Dokumentvorschau.',
        pdfWaitPlaceholder: 'Dokumentvorschau wird geladen...',

        loading: 'Das Formular wird analysiert. Bitte habe einen kurzen Moment Geduld.',
        thinking: 'Eingabe wird verarbeitet...',
        error: 'Bei der Analyse des Dokuments ist ein Fehler aufgetreten.',
        connError: 'Die Verbindung zum Dienst konnte nicht hergestellt werden.',
        downloadError: 'Das ausgefüllte Dokument konnte nicht heruntergeladen werden.',
        editErrorGeneric: 'Die Änderung konnte nicht gespeichert werden.',
        skipped: 'Feld übersprungen',
        inputPlaceholder: 'Antwort eingeben...',
        completedInputPlaceholder: 'Formular abgeschlossen. Zum Ändern oben auf eine Antwort klicken.',
        helpOpenInputPlaceholder: 'Hilfefenster ist geöffnet. Bitte dort fragen oder zuerst schließen.',
        skipBtn: 'Überspringen',
        editTooltip: 'Antwort bearbeiten',
        askAboutFieldBtn: 'Fragen?',
        closeBtn: 'Schließen',
        confirmSelectionBtn: 'Auswahl bestätigen',
        helpTooltip: 'Frage unklar? Hier erhältst du eine einfache Erklärung zu diesem Feld.',
        ttsTooltip: 'Text vorlesen',
        miniTitle: 'Erklärung zum aktuellen Feld',
        localBtn: 'Lokal (Ollama)',
        cloudBtn: 'Cloud (Gemini)',
        localHint: '<strong>Lokale Verarbeitung:</strong> Deine Frage wird über Ollama direkt auf diesem Gerät beantwortet, ohne dass Daten übertragen werden. Die Sprachausgabe ist hier aus Datenschutzgründen deaktiviert.',
        cloudHint: '<strong>Cloud-Verarbeitung:</strong> Deine Frage wird über Google Gemini beantwortet. Formularwerte werden nicht übertragen, bitte gib hier keine persönlichen Daten ein.',
        emptyHint: 'Stelle hier eine Verständnisfrage zum aktuellen Feld. Deine Rückfrage wird <strong>nicht</strong> in das PDF eingetragen.',
        miniInputPlaceholder: 'Frage zu diesem Feld eingeben...',
        askBtn: 'Senden',
        miniLoadingLocal: 'Lokales Modell erstellt eine Antwort...',
        miniLoadingCloud: 'Antwort wird erstellt...',
        miniError: 'Die Erklärung konnte momentan nicht geladen werden.',
        listenBtn: 'Vorlesen',
        stopBtn: 'Stopp',
        mobileTabChat: 'Chat',
        mobileTabPdf: 'Dokument',
        mobilePdfOpenBtn: 'PDF im Vollbild öffnen'
    },

    Arabisch: {
        appTitle: 'مساعد الاستمارات الذكي',
        themeLightTitle: 'تفعيل الوضع الفاتح',
        themeDarkTitle: 'تفعيل الوضع الداكن',
        guideBtn: 'التعليمات',
        restartBtn: 'البدء من جديد',
        downloadReadyBtn: 'تحميل ملف PDF',
        downloadIncompleteBtn: 'الملف غير مكتمل',
        sessionTimerHover: 'تنتهي جلستك عند التوقف عن الاستخدام خلال {time}. إذا لم تكمل الاستمارة وتقم بتحميلها قبل انتهاء الوقت، فستُحذف إجاباتك تلقائياً.',
        sessionTimerExpired: 'انتهت الجلسة بعد ساعتين من التوقف عن الاستخدام. تم حذف إجاباتك السابقة لحماية بياناتك، يرجى البدء من جديد.',
        modalTitle: 'دليل الاستخدام',
        modalSubtitle: 'يوضح هذا الدليل أهم وظائف التطبيق لمساعدتك على تعبئة الاستمارة بدقة وبشكل كامل.',
        step1Title: '1. اختيار الملف واللغة',
        step1Text: 'اختر ملف PDF القابل للتعبئة في صفحة البداية وتأكد منه في المعاينة الجانبية. بعد ذلك حدد اللغة المطلوبة واضغط على <strong>«بدء التحليل»</strong>.',
        step2Title: '2. الحقول الإلزامية (*) وتنسيق الكتابة',
        step2Text: 'يطرح المساعد الأسئلة واحداً تلو الآخر في المحادثة. تُميَّز <strong>الحقول الإلزامية</strong> بعلامة <span class="text-danger-bold">*</span> حمراء. يرجى كتابة جميع البيانات <strong>بالأحرف اللاتينية</strong> كما وردت في جواز السفر أو الهوية. يتم التحقق تلقائياً من التنسيقات مثل التاريخ (<code>TT.MM.JJJJ</code>) والرقم الضريبي (11 رقماً) ورقم IBAN. يمكنك تجاوز الحقول الاختيارية عبر زر <strong>«تخطي»</strong>.',
        step3Title: '3. خيارات التحديد والجداول',
        step3Text: 'تظهر مربعات الاختيار كأزرار قابلة للنقر أسفل السؤال. في <strong>الاختيار الفردي</strong> تكفي نقرة واحدة للإرسال، بينما في <strong>الاختيار المتعدد</strong> تحدد الخيارات المناسبة ثم تؤكد اختيارك. وفي الجداول المتكررة يمكنك إضافة سطر جديد بالإجابة بـ <strong>نعم</strong> أو <strong>لا</strong>.',
        step4Title: '4. المعاينة وتعديل الإجابات',
        step4Text: 'تعرض المعاينة الجانبية حالة المستند بشكل فوري، ويظهر الحقل الحالي دائماً <span class="text-danger-bold">بإطار أحمر</span>. لتصحيح أي إجابة سابقة، انقر على فقاعة إجابتك الزرقاء في المحادثة واحفظ القيمة الجديدة. يظهر الحقل المعدل <span class="text-success-bold">باللون الأخضر</span> وتُحدَّث الأسئلة المرتبطة تلقائياً.',
        step5Title: '5. القراءة الصوتية وشرح المصطلحات',
        step5Text: 'يمكنك الاستماع إلى أي سؤال عبر رمز مكبر الصوت بجانبه. إذا كان أحد المصطلحات الرسمية غير واضح، افتح نافذة المساعدة عبر زر <strong>«أسئلة؟»</strong>. يمكنك الاختيار بين المعالجة المحلية عبر <strong>Ollama</strong> على جهازك أو المعالجة السحابية عبر <strong>Google Gemini</strong>، ولا تُكتب هذه الاستفسارات داخل ملف PDF.',
        step6Title: '6. التحميل وإدارة الجلسة',
        step6Text: 'يعرض الشريط أعلى المحادثة مستوى التقدم في تعبئة الحقول. عند الانتهاء من جميع الأسئلة، يمكنك حفظ الملف النهائي بدون إطارات ملونة عبر <strong>«تحميل ملف PDF»</strong>. وعبر <strong>«البدء من جديد»</strong> تُنهي الجلسة الحالية وتُمسح البيانات المدخلة فوراً.',
        privacyNotice: '<strong>حماية البيانات (Privacy by Design):</strong> يتم تحليل الاستمارة الفارغة فقط لفهم بنيتها. تبقى جميع إجاباتك الشخصية في الذاكرة المحلية للجهاز وتُكتب مباشرة في ملف PDF ثم تُحذف تلقائياً عند انتهاء الجلسة.',
        modalCloseBtn: 'إغلاق',

        welcomeTitle: 'مرحباً بك في مساعد الاستمارات الذكي',
        welcomeIntro: 'تساعدك هذه الأداة على تعبئة استمارات PDF الرسمية بطريقة منظمة وواضحة خطوة بخطوة.',
        welcomeGoal1: '<strong>حوار منظم:</strong> بدلاً من صفحات الاستمارات المزدحمة، تجيب في المحادثة عن سؤال واضح في كل خطوة.',
        welcomeGoal2: '<strong>دعم متعدد اللغات:</strong> تتوفر الواجهة بأربع لغات مع ميزة القراءة الصوتية وشرح مبسط للمصطلحات الرسمية.',
        welcomeGoal3: '<strong>معاينة فورية للمستند:</strong> تُفحص المدخلات تلقائياً وتُكتب مباشرة في الاستمارة مع إمكانية تعديلها في أي وقت.',
        welcomeAiNotice: '<strong>استخدام الذكاء الاصطناعي والخصوصية:</strong> يُستخدم الذكاء الاصطناعي فقط لتحليل بنية <strong>الاستمارة الفارغة</strong> وصياغة الأسئلة المناسبة لك. أما بياناتك الشخصية فتبقى محمية على جهازك وتُكتب محلياً في ملف PDF.',
        welcomeContinueBtn: 'المتابعة إلى البدء',

        startDialogTitle: 'إرشادات قبل التعبئة',
        startDialogSubtitle: 'اتبع هذه القواعد الأساسية لإكمال الاستمارة بدقة:',
        startTipRequired: '<span class="text-danger-bold">* الحقول الإلزامية:</span> يرجى إدخال جميع البيانات بالأحرف اللاتينية كما هي في الوثائق الرسمية.',
        startTipSkip: '<strong>الحقول الاختيارية:</strong> يمكنك تجاوز أي حقل غير إلزامي عبر زر «تخطي».',
        startTipPdfEdit: '<strong>تعديل الإجابات:</strong> انقر على أي إجابة سابقة في المحادثة لتعديل قيمتها.',
        startTipHelpTts: '<strong>الاستماع والمساعدة:</strong> استخدم رمز الصوت للاستماع للسؤال أو زر «أسئلة؟» لتوضيح المصطلحات.',
        startDialogGuideHint: 'تجد الشرح الكامل لجميع الوظائف في الأعلى ضمن <strong>«التعليمات»</strong>.',
        startDialogOpenGuideBtn: 'فتح التعليمات',
        startDialogAnalyzing: 'جاري تحليل الاستمارة في الخلفية...',
        startDialogReady: 'اكتمل تحليل الاستمارة. يمكنك البدء بالتعبئة الآن.',
        startDialogContinueBtn: 'بدء التعبئة',

        configTitle: 'إعداد الاستمارة',
        configSubtitle: 'اختر ملف PDF وحدد اللغة المطلوبة لبدء المحادثة.',
        selectFileLabel: 'اختيار الملف',
        selectPdfPrompt: 'اختر ملف PDF',
        dragDropHint: 'انقر هنا أو اسحب الملف إلى هذا المربع',
        fileSizeLabel: 'حجم الملف',
        chooseFileBtn: 'استعراض',
        selectLangLabel: 'اختيار اللغة',
        startBtn: 'بدء التحليل',
        noFilePlaceholder: 'ستظهر معاينة المستند هنا بعد اختيار الملف.',
        pdfWaitPlaceholder: 'جاري تحميل معاينة المستند...',

        loading: 'جاري تحليل الاستمارة، يرجى الانتظار قليلاً.',
        thinking: 'جاري معالجة الإجابة...',
        error: 'حدث خطأ أثناء تحليل المستند.',
        connError: 'تعذر الاتصال بالخدمة في الوقت الحالي.',
        downloadError: 'تعذر تحميل المستند المعبأ.',
        editErrorGeneric: 'تعذر حفظ التعديل.',
        skipped: 'تم تخطي الحقل',
        inputPlaceholder: 'اكتب الإجابة هنا...',
        completedInputPlaceholder: 'اكتملت الاستمارة. للتعديل انقر على أي إجابة سابقة في الأعلى.',
        helpOpenInputPlaceholder: 'نافذة المساعدة مفتوحة. يرجى طرح سؤالك فيها أو إغلاقها أولاً.',
        skipBtn: 'تخطي',
        editTooltip: 'تعديل الإجابة',
        askAboutFieldBtn: 'أسئلة؟',
        closeBtn: 'إغلاق',
        confirmSelectionBtn: 'تأكيد الاختيار',
        helpTooltip: 'هل السؤال غير واضح؟ اضغط هنا للحصول على شرح مبسط لهذا الحقل.',
        ttsTooltip: 'قراءة النص',
        miniTitle: 'شرح الحقل الحالي',
        localBtn: 'محلي (Ollama)',
        cloudBtn: 'سحابي (Gemini)',
        localHint: '<strong>معالجة محلية:</strong> تتم الإجابة عن سؤالك محلياً على هذا الجهاز عبر Ollama دون إرسال أي بيانات للخارج. تم تعطيل القراءة الصوتية هنا لحماية خصوصيتك.',
        cloudHint: '<strong>معالجة سحابية:</strong> تتم معالجة سؤالك عبر Google Gemini دون إرسال قيم الاستمارة. يرجى عدم إدخال بيانات شخصية هنا.',
        emptyHint: 'اطرح سؤالك الاستفساري حول هذا الحقل هنا، ولن تتم كتابته داخل ملف PDF.',
        miniInputPlaceholder: 'اكتب سؤالك حول هذا الحقل...',
        askBtn: 'إرسال',
        miniLoadingLocal: 'يقوم النموذج المحلي بإعداد الإجابة...',
        miniLoadingCloud: 'جاري إعداد الإجابة...',
        miniError: 'تعذر تحميل الشرح في الوقت الحالي.',
        listenBtn: 'استماع',
        stopBtn: 'إيقاف',
        mobileTabChat: 'المحادثة',
        mobileTabPdf: 'المستند',
        mobilePdfOpenBtn: 'فتح ملف PDF بملء الشاشة'
    },

    Türkisch: {
        appTitle: 'YZ Form Asistanı',
        themeLightTitle: 'Açık temayı etkinleştir',
        themeDarkTitle: 'Koyu temayı etkinleştir',
        guideBtn: 'Kılavuz',
        restartBtn: 'Yeniden başla',
        downloadReadyBtn: 'PDF indir',
        downloadIncompleteBtn: 'PDF eksik',
        sessionTimerHover: 'İşlem yapılmazsa oturumunuz {time} içinde sona erer. Bu süre dolmadan formu indirmezseniz girdiğiniz bilgiler otomatik olarak silinir.',
        sessionTimerExpired: 'Oturumunuz 2 saat işlem yapılmadığı için sona erdi. Bilgileriniz veri güvenliği için silindi, lütfen formu yeniden başlatın.',
        modalTitle: 'Kullanım Kılavuzu',
        modalSubtitle: 'Bu genel bakış, formunuzu eksiksiz ve hatasız doldurabilmeniz için temel işlevleri açıklar.',
        step1Title: '1. Form ve Dil Seçimi',
        step1Text: 'Başlangıç sayfasında doldurulabilir PDF dosyanızı seçin ve sağ taraftaki önizlemeden kontrol edin. Ardından istediğiniz dili belirleyip <strong>«Başlat ve analiz et»</strong> düğmesiyle analizi başlatın.',
        step2Title: '2. Zorunlu Alanlar (*) ve Yazım Biçimi',
        step2Text: 'Asistan tüm soruları sohbette sırayla yöneltir. <strong>Zorunlu alanlar</strong> kırmızı bir <span class="text-danger-bold">*</span> işaretiyle gösterilir. Lütfen tüm bilgileri kimlik belgelerinizde yer aldığı gibi <strong>Latin harfleriyle</strong> girin. Tarih (<code>GG.AA.YYYY</code>), 11 haneli Vergi Kimlik Numarası ve IBAN biçimleri otomatik olarak denetlenir. İsteğe bağlı alanları <strong>«Atla»</strong> düğmesiyle geçebilirsiniz.',
        step3Title: '3. Seçim Alanları ve Tablolar',
        step3Text: 'İşaretleme kutuları sorunun altında tıklanabilir düğmeler olarak gösterilir. <strong>Tekli seçimde</strong> tek bir tıklama yeterlidir. <strong>Çoklu seçimde</strong> uygun seçenekleri işaretleyip seçiminizi onaylarsınız. Tekrarlayan tablo satırlarını <strong>Evet</strong> veya <strong>Hayır</strong> yanıtıyla yönetebilirsiniz.',
        step4Title: '4. Önizleme ve Sonradan Düzeltme',
        step4Text: 'Sağ tarafta belgenizin güncel durumunu her an görebilirsiniz ve aktif alan <span class="text-danger-bold">kırmızı çerçeve</span> ile vurgulanır. Bir yanıtı değiştirmek için sohbetteki mavi yanıt balonunuza tıklayıp yeni değeri kaydedin. Düzenlenen alan önizlemede <span class="text-success-bold">yeşil</span> görünür ve bağlı sorular otomatik güncellenir.',
        step5Title: '5. Sesli Okuma ve Terim Açıklaması',
        step5Text: 'Sorunun yanındaki hoparlör simgesiyle metni sesli dinleyebilirsiniz. Formdaki bir terim anlaşılır değilse <strong>«Soru?»</strong> düğmesiyle yardım penceresini açın. Burada cihazınızda çalışan <strong>Ollama</strong> ile bulut tabanlı <strong>Google Gemini</strong> arasında seçim yapabilirsiniz ve bu sorular PDF dosyasına yazılmaz.',
        step6Title: '6. İndirme ve Oturum Yönetimi',
        step6Text: 'Sohbetin üzerindeki gösterge ilerleme durumunuzu sürekli bildirir. Tüm sorular tamamlandığında renkli çerçeveler olmadan nihai belgeyi <strong>«PDF indir»</strong> düğmesiyle kaydedebilirsiniz. <strong>«Yeniden başla»</strong> seçeneği mevcut oturumu sonlandırır ve girilen verileri bellekten hemen temizler.',
        privacyNotice: '<strong>Veri Gizliliği (Privacy by Design):</strong> Yapı analizi için yalnızca boş PDF formu değerlendirilir. Kişisel yanıtlarınız yerel bellekte tutulur, doğrudan PDF dosyasına işlenir ve oturum sonunda otomatik olarak silinir.',
        modalCloseBtn: 'Kapat',

        welcomeTitle: 'YZ Form Asistanına Hoş Geldiniz',
        welcomeIntro: 'Bu uygulama, resmi PDF formlarını ekranda düzenli ve anlaşılır bir şekilde doldurmanıza yardımcı olur.',
        welcomeGoal1: '<strong>Adım Adım Diyalog:</strong> Karmaşık form sayfaları yerine sohbette her seferinde net bir soruyu yanıtlarsınız.',
        welcomeGoal2: '<strong>Çok Dilli Destek:</strong> Arayüz dört dil seçeneğinin yanı sıra sesli okuma ve resmi terimler için sade açıklamalar sunar.',
        welcomeGoal3: '<strong>Canlı Belge Önizleme:</strong> Girdiğiniz veriler biçimsel olarak kontrol edilir, anında forma aktarılır ve her zaman düzeltilebilir.',
        welcomeAiNotice: '<strong>Yapay Zeka Kullanımı ve Gizlilik:</strong> Yapay zeka yalnızca <strong>boş formun</strong> yapısını anlamak ve uygun soruları oluşturmak için kullanılır. Kişisel bilgileriniz cihazınızda gizli kalır ve yerel olarak PDF dosyasına yazılır.',
        welcomeContinueBtn: 'Başlangıca geç',

        startDialogTitle: 'Doldurma Öncesi Bilgiler',
        startDialogSubtitle: 'Formu sorunsuz tamamlamak için şu temel kurallara dikkat edin:',
        startTipRequired: '<span class="text-danger-bold">* Zorunlu alanlar:</span> Tüm bilgileri resmi kimlik belgelerinizdeki gibi Latin harfleriyle girin.',
        startTipSkip: '<strong>İsteğe bağlı alanlar:</strong> Zorunlu olmayan soruları istediğiniz zaman «Atla» düğmesiyle geçebilirsiniz.',
        startTipPdfEdit: '<strong>Yanıtları düzeltme:</strong> Kayıtlı bir değeri değiştirmek için sohbetteki mavi yanıtınıza tıklayın.',
        startTipHelpTts: '<strong>Sesli okuma ve yardım:</strong> Dinlemek için hoparlör simgesini, terim açıklaması için «Soru?» düğmesini kullanın.',
        startDialogGuideHint: 'Tüm işlevlerin ayrıntılı açıklamasına üst menüdeki <strong>«Kılavuz»</strong> bölümünden ulaşabilirsiniz.',
        startDialogOpenGuideBtn: 'Kılavuzu aç',
        startDialogAnalyzing: 'Form arka planda analiz ediliyor...',
        startDialogReady: 'Analiz tamamlandı. Şimdi formu doldurmaya başlayabilirsiniz.',
        startDialogContinueBtn: 'Doldurmaya başla',

        configTitle: 'Form Ayarları',
        configSubtitle: 'İşleme başlamak için PDF belgenizi ve kullanmak istediğiniz dili seçin.',
        selectFileLabel: 'Dosya seçin',
        selectPdfPrompt: 'PDF dosyası seçin',
        dragDropHint: 'Tıklayın veya dosyayı bu alana sürükleyin',
        fileSizeLabel: 'Dosya boyutu',
        chooseFileBtn: 'Gözat',
        selectLangLabel: 'Dil seçin',
        startBtn: 'Başlat ve analiz et',
        noFilePlaceholder: 'Dosya seçildikten sonra belge önizlemesi burada görünür.',
        pdfWaitPlaceholder: 'Belge önizlemesi yükleniyor...',

        loading: 'Form analiz ediliyor, lütfen kısa bir süre bekleyin.',
        thinking: 'Yanıt işleniyor...',
        error: 'Belge analiz edilirken bir hata oluştu.',
        connError: 'Hizmetle bağlantı kurulamadı.',
        downloadError: 'Doldurulan belge indirilemedi.',
        editErrorGeneric: 'Değişiklik kaydedilemedi.',
        skipped: 'Alan atlandı',
        inputPlaceholder: 'Yanıtınızı girin...',
        completedInputPlaceholder: 'Form tamamlandı. Değiştirmek için yukarıdaki bir yanıta tıklayın.',
        helpOpenInputPlaceholder: 'Yardım penceresi açık. Lütfen sorunuzu oraya yazın veya önce kapatın.',
        skipBtn: 'Atla',
        editTooltip: 'Yanıtı düzenle',
        askAboutFieldBtn: 'Soru?',
        closeBtn: 'Kapat',
        confirmSelectionBtn: 'Seçimi onayla',
        helpTooltip: 'Soru anlaşılır değil mi? Bu alan hakkında sade bir açıklama almak için tıklayın.',
        ttsTooltip: 'Metni sesli oku',
        miniTitle: 'Mevcut Alan İçin Açıklama',
        localBtn: 'Yerel (Ollama)',
        cloudBtn: 'Bulut (Gemini)',
        localHint: '<strong>Yerel İşleme:</strong> Sorunuz dışarıya hiçbir veri aktarılmadan Ollama üzerinden doğrudan bu cihazda yanıtlanır. Gizlilik nedeniyle sesli okuma burada devre dışıdır.',
        cloudHint: '<strong>Bulut İşleme:</strong> Sorunuz Google Gemini üzerinden yanıtlanır. Form verileri gönderilmez, lütfen buraya kişisel veri yazmayın.',
        emptyHint: 'Bu alanla ilgili merak ettiğiniz soruyu buraya yazabilirsiniz. Sorunuz PDF belgesine <strong>yazılmaz</strong>.',
        miniInputPlaceholder: 'Bu alanla ilgili sorunuzu yazın...',
        askBtn: 'Gönder',
        miniLoadingLocal: 'Yerel model yanıt hazırlıyor...',
        miniLoadingCloud: 'Yanıt hazırlanıyor...',
        miniError: 'Açıklama şu anda yüklenemedi.',
        listenBtn: 'Dinle',
        stopBtn: 'Durdur',
        mobileTabChat: 'Sohbet',
        mobileTabPdf: 'Belge',
        mobilePdfOpenBtn: 'PDF belgesini tam ekranda aç'
    },

    Englisch: {
        appTitle: 'AI Form Assistant',
        themeLightTitle: 'Switch to light theme',
        themeDarkTitle: 'Switch to dark theme',
        guideBtn: 'Guide',
        restartBtn: 'Restart',
        downloadReadyBtn: 'Download PDF',
        downloadIncompleteBtn: 'PDF incomplete',
        sessionTimerHover: 'Your session ends after {time} of inactivity. If you do not finish and download your form within this time, your entries will be cleared automatically.',
        sessionTimerExpired: 'Your session expired after 2 hours of inactivity. Your previous entries were cleared for privacy, please restart the form.',
        modalTitle: 'User Guide',
        modalSubtitle: 'This overview explains all core functions so you can complete your form accurately from start to finish.',
        step1Title: '1. Select Form and Language',
        step1Text: 'Choose your fillable PDF file on the start page and check the document preview on the right. Afterwards, select your preferred language and start the analysis via <strong>"Start and analyze"</strong>.',
        step2Title: '2. Required Fields (*) and Input Formats',
        step2Text: 'The assistant asks one question at a time in the chat. <strong>Required fields</strong> are marked with a red <span class="text-danger-bold">*</span>. Please enter all details in <strong>Latin characters</strong> as shown on your official documents. Formats such as dates (<code>DD.MM.YYYY</code>), the 11-digit Tax ID, and IBANs are checked automatically. Optional fields can be skipped via <strong>"Skip"</strong>.',
        step3Title: '3. Selection Options and Tables',
        step3Text: 'Checkboxes and radio buttons appear as clickable buttons below the question. For <strong>single selection</strong>, one click submits your answer immediately. For <strong>multiple selection</strong>, mark all applicable options and confirm your choice afterwards. Repeating table rows are controlled through a short <strong>Yes</strong> or <strong>No</strong> question.',
        step4Title: '4. Live Preview and Editing Answers',
        step4Text: 'The preview on the right shows the current state of your document at all times, with the active field <span class="text-danger-bold">outlined in red</span>. To revise a previous answer, click your blue chat bubble and save the updated value. Edited fields are <span class="text-success-bold">highlighted in green</span> and dependent follow-up questions adjust automatically.',
        step5Title: '5. Read Aloud and Term Explanations',
        step5Text: 'Use the speaker icon next to any question to listen to the text aloud. Whenever an official term is unclear, click <strong>"Questions?"</strong> to open the help panel. There you can choose between local processing via <strong>Ollama</strong> on your device and cloud processing via <strong>Google Gemini</strong>. Questions asked in the help panel are never written into the PDF.',
        step6Title: '6. Completion and Session Control',
        step6Text: 'The indicator above the chat keeps track of your progress across all form fields. Once every field has been answered, click <strong>"Download PDF"</strong> to save the clean document without colored borders. Clicking <strong>"Restart"</strong> ends the current session and clears all stored inputs from memory immediately.',
        privacyNotice: '<strong>Data Protection (Privacy by Design):</strong> Only the blank PDF form is evaluated once for structural analysis. Your personal answers stay in local memory, are written directly into the PDF, and are deleted automatically when the session ends.',
        modalCloseBtn: 'Close',

        welcomeTitle: 'Welcome to the AI Form Assistant',
        welcomeIntro: 'This application helps you complete official PDF forms clearly and systematically on your screen.',
        welcomeGoal1: '<strong>Guided Dialogue:</strong> Instead of crowded form pages, you answer one clearly phrased question at a time in the chat.',
        welcomeGoal2: '<strong>Multilingual Support:</strong> The interface offers four languages along with audio playback and plain explanations for official terms.',
        welcomeGoal3: '<strong>Live Document Preview:</strong> Your entries are validated automatically, written straight into the form, and remain editable at any point.',
        welcomeAiNotice: '<strong>AI Usage and Privacy:</strong> Artificial intelligence is used solely to analyze the structure of your <strong>blank form</strong> and generate clear questions. Your personal inputs remain private on your device and are written locally into your PDF.',
        welcomeContinueBtn: 'Continue to start',

        startDialogTitle: 'Notes Before Filling Out',
        startDialogSubtitle: 'Keep these basic rules in mind for smooth completion:',
        startTipRequired: '<span class="text-danger-bold">* Required fields:</span> Enter all information in Latin script exactly as shown on your official ID documents.',
        startTipSkip: '<strong>Optional fields:</strong> Non-mandatory fields can be left blank at any time using the "Skip" button.',
        startTipPdfEdit: '<strong>Editing answers:</strong> Click any of your blue answer bubbles in the chat to revise a previously entered value.',
        startTipHelpTts: '<strong>Audio and help:</strong> Use the speaker icon for audio playback or click "Questions?" for a short explanation.',
        startDialogGuideHint: 'A full description of all features is available in the top bar under <strong>"Guide"</strong>.',
        startDialogOpenGuideBtn: 'Open guide',
        startDialogAnalyzing: 'Analyzing your form in the background...',
        startDialogReady: 'Analysis complete. You can now start filling out the form.',
        startDialogContinueBtn: 'Start filling out',

        configTitle: 'Form Setup',
        configSubtitle: 'Select your PDF document and choose your preferred language to begin.',
        selectFileLabel: 'Select file',
        selectPdfPrompt: 'Select PDF file',
        dragDropHint: 'Click here or drag a file into this box',
        fileSizeLabel: 'File size',
        chooseFileBtn: 'Browse',
        selectLangLabel: 'Choose language',
        startBtn: 'Start and analyze',
        noFilePlaceholder: 'The document preview appears here once a file is selected.',
        pdfWaitPlaceholder: 'Loading document preview...',

        loading: 'Analyzing your form. Please wait a moment.',
        thinking: 'Processing answer...',
        error: 'An error occurred while analyzing the document.',
        connError: 'Could not establish a connection to the service.',
        downloadError: 'Could not download the completed document.',
        editErrorGeneric: 'Could not save the change.',
        skipped: 'Field skipped',
        inputPlaceholder: 'Enter your answer...',
        completedInputPlaceholder: 'Form completed. Click any previous answer above to make changes.',
        helpOpenInputPlaceholder: 'Help panel is open. Please ask there or close it first.',
        skipBtn: 'Skip',
        editTooltip: 'Edit answer',
        askAboutFieldBtn: 'Questions?',
        closeBtn: 'Close',
        confirmSelectionBtn: 'Confirm selection',
        helpTooltip: 'Unclear question? Click here to get a simple explanation for this field.',
        ttsTooltip: 'Read aloud',
        miniTitle: 'Field Explanation',
        localBtn: 'Local (Ollama)',
        cloudBtn: 'Cloud (Gemini)',
        localHint: '<strong>Local Processing:</strong> Your question is answered directly on this device via Ollama without transferring any data. Read-aloud is disabled here for privacy.',
        cloudHint: '<strong>Cloud Processing:</strong> Your question is answered via Google Gemini without sending form entries. Please do not enter personal data here.',
        emptyHint: 'Ask a comprehension question about this field here. Your question will <strong>not</strong> be entered into the PDF.',
        miniInputPlaceholder: 'Enter a question about this field...',
        askBtn: 'Send',
        miniLoadingLocal: 'Local model is preparing an answer...',
        miniLoadingCloud: 'Preparing answer...',
        miniError: 'Could not load the explanation right now.',
        listenBtn: 'Listen',
        stopBtn: 'Stop',
        mobileTabChat: 'Chat',
        mobileTabPdf: 'Document',
        mobilePdfOpenBtn: 'Open PDF in fullscreen'
    }
};

export function getUiTranslation(sprache: string): UiTranslation {
    return UI_TRANSLATIONS[sprache as Language] || UI_TRANSLATIONS.Deutsch;
}
