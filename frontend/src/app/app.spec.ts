import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { App } from './app';
import { MiniChatComponent } from './components/mini-chat/mini-chat.component';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient()]
    }).compileComponents();
  });

  it('erstellt die Hauptkomponente im Startzustand', () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    expect(app).toBeTruthy();
    expect(app.phase).toBe('SETUP');
  });

  it('zeigt den Anwendungstitel in der Navigationsleiste an', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.querySelector('h2')?.textContent).toContain('AI Formular-Assistent');
  });

  it('wechselt die mobile Ansicht zwischen Chat und Dokument', () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    expect(app.mobileTab).toBe('chat');
    app.setMobileTab('pdf');
    expect(app.mobileTab).toBe('pdf');
  });

  it('öffnet beim Laden das Begrüßungsfenster und schließt es auf Abruf', () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    expect(app.showWelcomeDialog).toBe(true);
    app.closeWelcomeDialog();
    expect(app.showWelcomeDialog).toBe(false);
  });

  it('zeigt während einer Sitzung die Restzeit und bei Mauskontakt den Ablaufhinweis an', async () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    app.phase = 'CHAT';
    app.sessionExpiresAt = Date.now() + 7195 * 1000;
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const badge = compiled.querySelector('.session-timer-badge');
    const trigger = compiled.querySelector('.brand-timer-trigger') as HTMLElement;
    expect(badge?.textContent).toContain('01:59:');
    expect(compiled.querySelector('.session-hover-tooltip')).toBeNull();

    trigger.dispatchEvent(new MouseEvent('mouseenter'));
    fixture.detectChanges();
    expect(compiled.querySelector('.session-hover-tooltip')?.textContent).toContain('Deine Sitzung endet bei Inaktivität in');
  });

  it('zeigt unter einer Frage die Hilfeschaltfläche und blendet den Hinweis bei Mauskontakt ein', async () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    app.phase = 'CHAT';
    app.messages = [{ role: 'assistant', content: 'Wie lautet Ihr Vorname?', fieldId: 'vorname' }];
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const wrapper = compiled.querySelector('.ask-field-wrapper') as HTMLElement;
    expect(compiled.querySelector('.ask-field-btn')?.textContent?.trim()).toBe('Fragen?');
    expect(compiled.querySelector('.ask-field-tooltip')).toBeNull();

    wrapper.dispatchEvent(new MouseEvent('mouseenter'));
    fixture.detectChanges();
    expect(compiled.querySelector('.ask-field-tooltip')?.textContent).toContain('einfache Erklärung');

    wrapper.dispatchEvent(new MouseEvent('mouseleave'));
    fixture.detectChanges();
    expect(compiled.querySelector('.ask-field-tooltip')).toBeNull();
  });

  it('hebt das Pflichtfeld-Sternchen im Chat farblich hervor', async () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    app.phase = 'CHAT';
    app.messages = [{ role: 'assistant', content: 'Wie lautet Ihr Vorname? *', fieldId: 'vorname' }];
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const star = compiled.querySelector('.msg-text .required-star');
    expect(star).toBeTruthy();
    expect(star?.textContent).toBe('*');
  });

  it('aktiviert die Sendeschaltfläche bei Mehrfachauswahl ab einer markierten Option', async () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    app.phase = 'CHAT';
    app.messages = [{
      role: 'assistant',
      content: 'Womit heizen Sie?',
      fieldId: '__CBGROUP_0__',
      multiSelect: true,
      options: [{ id: 'strom', label: 'Strom' }, { id: 'gas', label: 'Gas' }],
      selectedOptions: []
    }];
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const sendBtn = compiled.querySelector('.input-row .btn-send') as HTMLButtonElement;
    expect(sendBtn.disabled).toBe(true);
    expect(sendBtn.textContent?.trim()).toBe('➤');

    const firstChip = compiled.querySelector('.option-chip-btn') as HTMLButtonElement;
    firstChip.click();
    fixture.detectChanges();

    expect(sendBtn.disabled).toBe(false);
    expect(sendBtn.textContent?.trim()).toBe('➤');
  });

  it('deaktiviert das Textfeld nach Abschluss des Formulars und erlaubt weiterhin Korrekturen', async () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    app.phase = 'CHAT';
    app.isFormComplete = true;
    app.messages = [
      { role: 'user', content: 'Max', displayContent: 'Max', fieldId: 'vorname' },
      { role: 'assistant', content: 'Alle Fragen sind beantwortet.' }
    ];
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const textarea = compiled.querySelector('.input-row textarea') as HTMLTextAreaElement;
    expect(textarea.disabled).toBe(true);

    const userBubble = compiled.querySelector('.msg-user') as HTMLElement;
    userBubble.click();
    fixture.detectChanges();
    expect(compiled.querySelector('.inline-edit-input')).toBeTruthy();
  });

  it('trennt lokalen und Cloud-Verlauf im Mini-Chat und blendet Vorlesen lokal aus', async () => {
    const fixture = TestBed.createComponent(MiniChatComponent);
    const comp = fixture.componentInstance;
    comp.sprache = 'Deutsch';
    comp.selectedProvider = 'local';
    comp.localMessages = [
      { role: 'user', content: 'Lokale Frage', provider: 'local', fieldQuestion: 'Wie lautet Ihre Steuer-ID?' },
      { role: 'assistant', content: 'Lokale Erklärung', provider: 'local' }
    ];
    comp.cloudMessages = [
      { role: 'assistant', content: 'Cloud-Erklärung', provider: 'cloud' }
    ];
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const miniBox = compiled.querySelector('.mini-chat-box');
    const switchBtns = compiled.querySelectorAll('.switch-btn') as NodeListOf<HTMLButtonElement>;
    expect(miniBox?.classList.contains('local-mode')).toBe(true);
    expect(compiled.textContent).toContain('Lokale Erklärung');
    expect(compiled.textContent).not.toContain('Cloud-Erklärung');
    expect(compiled.querySelectorAll('.mini-tts-btn').length).toBe(0);
    expect(compiled.querySelector('.provider-hint')?.textContent).toContain('Sprachausgabe ist hier aus Datenschutzgründen deaktiviert');

    switchBtns[1].click();
    fixture.detectChanges();
    expect(miniBox?.classList.contains('local-mode')).toBe(false);
    expect(compiled.textContent).toContain('Cloud-Erklärung');
    expect(compiled.textContent).not.toContain('Lokale Erklärung');
    expect(compiled.querySelectorAll('.mini-tts-btn').length).toBe(1);

    switchBtns[0].click();
    fixture.detectChanges();
    expect(miniBox?.classList.contains('local-mode')).toBe(true);
    expect(compiled.textContent).toContain('Lokale Erklärung');
    expect(compiled.querySelectorAll('.mini-tts-btn').length).toBe(0);
  });

  it('öffnet über mehrere Fragen hinweg immer denselben Mini-Chat direkt unter der geklickten Frage und sperrt das Hauptfeld', async () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    app.phase = 'CHAT';
    app.sessionId = 'sess-1';
    app.messages = [
      { role: 'assistant', content: '**Überblick:** Dieses Formular erfasst Ihre Wohnkosten.' },
      { role: 'assistant', content: 'Wie lautet Ihr Vorname?', fieldId: 'vorname' },
      { role: 'user', content: 'Max', displayContent: 'Max', fieldId: 'vorname' },
      { role: 'assistant', content: 'Wie lautet Ihre IBAN?', fieldId: 'iban' }
    ];
    fixture.detectChanges();
    await fixture.whenStable();

    const compiled = fixture.nativeElement as HTMLElement;
    const askButtons = compiled.querySelectorAll('.ask-field-btn') as NodeListOf<HTMLButtonElement>;
    const mainTextarea = compiled.querySelector('.input-row textarea') as HTMLTextAreaElement;
    expect(askButtons.length).toBe(2);
    expect(mainTextarea.disabled).toBe(false);

    askButtons[0].click();
    fixture.detectChanges();
    await fixture.whenStable();
    expect(compiled.querySelectorAll('app-mini-chat').length).toBe(1);
    expect(compiled.querySelector('.active-question-bar')?.textContent?.trim()).toBe('Wie lautet Ihr Vorname?');
    expect(mainTextarea.disabled).toBe(true);
    expect(mainTextarea.placeholder).toContain('Hilfefenster ist geöffnet');

    askButtons[1].click();
    fixture.detectChanges();
    await fixture.whenStable();
    expect(compiled.querySelectorAll('app-mini-chat').length).toBe(1);
    expect(compiled.querySelector('.active-question-bar')?.textContent?.trim()).toBe('Wie lautet Ihre IBAN?');
    expect(mainTextarea.disabled).toBe(true);

    askButtons[1].click();
    fixture.detectChanges();
    await fixture.whenStable();
    expect(compiled.querySelectorAll('app-mini-chat').length).toBe(0);
    expect(mainTextarea.disabled).toBe(false);
  });
});
