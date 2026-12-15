import { Component, ChangeDetectorRef, OnDestroy, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';

import { ApiService } from './services/api.service';
import { SpeechService } from './services/speech.service';
import { getUiTranslation, UiTranslation } from './ui-translations';
import { Message } from './models/chat.model';
import { FormField, Language } from './models/form.model';

import { NavbarComponent } from './components/navbar/navbar.component';
import { ChatComponent, ChatSessionUpdate } from './components/chat/chat.component';
import { PdfEditorComponent } from './components/pdf-editor/pdf-editor.component';
import { StartDialogComponent } from './components/start-dialog/start-dialog.component';
import { WelcomeDialogComponent } from './components/welcome-dialog/welcome-dialog.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    NavbarComponent,
    ChatComponent,
    PdfEditorComponent,
    StartDialogComponent,
    WelcomeDialogComponent
  ],
  templateUrl: './app.html',
  styleUrls: ['./app.css']
})
export class App implements OnDestroy {
  private static readonly SESSION_TTL_MS = 2 * 60 * 60 * 1000;

  @ViewChild(NavbarComponent) private navbar?: NavbarComponent;

  phase: 'SETUP' | 'CHAT' = 'SETUP';
  mobileTab: 'chat' | 'pdf' = 'chat';
  isLoading: boolean = false;
  showWelcomeDialog: boolean = true;
  showStartDialog: boolean = false;

  selectedFile: File | null = null;
  pdfUrl: SafeResourceUrl | null = null;
  private rawPdfBlobUrl: string | null = null;

  sprache: Language = 'Deutsch';
  readonly sprachen: Language[] = ['Deutsch', 'Arabisch', 'Türkisch', 'Englisch'];

  messages: Message[] = [];
  sessionId: string | null = null;
  sessionExpiresAt: number | null = null;
  formFields: FormField[] = [];
  isFormComplete: boolean = false;

  constructor(
    private apiService: ApiService,
    private speechService: SpeechService,
    private cdr: ChangeDetectorRef,
    private sanitizer: DomSanitizer
  ) { }

  get t(): UiTranslation {
    return getUiTranslation(this.sprache);
  }

  get rawPdfUrl(): string | null {
    return this.rawPdfBlobUrl;
  }

  setMobileTab(tab: 'chat' | 'pdf'): void {
    this.mobileTab = tab;
  }

  ngOnDestroy(): void {
    this.revokeCurrentPdfUrl();
    this.speechService.clearCache();
  }

  onFileSelected(event: Event): void {
    const file = (event.target as HTMLInputElement).files?.[0];
    if (file) this.setSelectedFile(file);
  }

  onDragOver(event: DragEvent): void {
    event.preventDefault();
  }

  onFileDrop(event: DragEvent): void {
    event.preventDefault();
    const file = event.dataTransfer?.files?.[0];
    if (file && file.type === 'application/pdf') {
      this.setSelectedFile(file);
    }
  }

  private setSelectedFile(file: File): void {
    this.selectedFile = file;
    this.setPdfFromBlob(file);
  }

  private refreshSessionTimer(): void {
    this.sessionExpiresAt = Date.now() + App.SESSION_TTL_MS;
  }

  /** Startet die Dokumentanalyse auf dem Server und wechselt in die Bearbeitungsansicht. */
  starten(): void {
    if (!this.selectedFile) return;
    this.phase = 'CHAT';
    this.mobileTab = 'chat';
    this.isLoading = true;
    this.showWelcomeDialog = false;
    this.showStartDialog = true;
    this.refreshSessionTimer();
    this.messages = [{ role: 'assistant', content: this.t.loading, isSystem: true }];

    this.apiService.uploadPdfAndStartSession(this.selectedFile, this.sprache).subscribe({
      next: (res) => {
        this.sessionId = res.session_id || null;
        this.messages = [];
        if (res.intro) {
          this.messages.push({ role: 'assistant', content: res.intro });
          this.speechService.preload(res.intro, this.sprache);
        }
        this.messages.push({
          role: 'assistant',
          content: res.reply,
          fieldId: res.current_field_id,
          options: res.options || undefined,
          multiSelect: !!res.multi_select,
          selectedOptions: []
        });
        this.speechService.preload(res.reply, this.sprache);
        this.isLoading = false;
        this.onSessionUpdate(res);
      },
      error: () => {
        this.messages = [{ role: 'assistant', content: this.t.error, isSystem: true }];
        this.isLoading = false;
        this.cdr.detectChanges();
      }
    });
  }

  /** Aktualisiert den Formularstatus und die PDF-Vorschau nach jeder Antwort. */
  onSessionUpdate(res: ChatSessionUpdate): void {
    this.refreshSessionTimer();
    if (res.fields) this.formFields = res.fields;
    if (res.is_complete !== undefined) this.isFormComplete = res.is_complete;
    if (res.pdf_base64) {
      this.renderLivePdf(res.pdf_base64, res.active_page, res.active_y);
    }
    this.cdr.detectChanges();
  }

  /** Lädt das fertig ausgefüllte PDF herunter und speichert die Datei lokal im Browser. */
  speichern(): void {
    if (!this.sessionId) return;

    this.apiService.downloadFilledPdf(this.sessionId).subscribe({
      next: (blob) => {
        this.refreshSessionTimer();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `Ausgefuellt_${this.selectedFile?.name || 'Formular.pdf'}`;
        a.click();
        window.URL.revokeObjectURL(url);
        this.cdr.detectChanges();
      },
      error: () => {
        this.messages.push({ role: 'assistant', content: this.t.downloadError, isSystem: true });
        this.cdr.detectChanges();
      }
    });
  }

  /** Beendet die laufende Sitzung und setzt die Anwendung auf die Startseite zurück. */
  zurueck(): void {
    if (this.sessionId) {
      this.apiService.deleteSession(this.sessionId).subscribe({ error: () => { } });
    }
    this.speechService.clearCache();
    this.revokeCurrentPdfUrl();
    this.phase = 'SETUP';
    this.mobileTab = 'chat';
    this.showStartDialog = false;
    this.selectedFile = null;
    this.messages = [];
    this.sessionId = null;
    this.sessionExpiresAt = null;
    this.formFields = [];
    this.isFormComplete = false;
  }

  closeWelcomeDialog(): void {
    this.showWelcomeDialog = false;
  }

  closeStartDialog(): void {
    this.showStartDialog = false;
  }

  openDetailedGuide(): void {
    this.showStartDialog = false;
    this.navbar?.openModal();
  }

  /** Wandelt Base64-Daten in eine Blob-URL um und springt zur aktuellen Position im PDF. */
  private renderLivePdf(base64Data: string, activePage: number = 1, activeY: number = 0): void {
    if (!base64Data) return;
    const byteCharacters = atob(base64Data);
    const byteNumbers = new Array(byteCharacters.length);
    for (let i = 0; i < byteCharacters.length; i++) {
      byteNumbers[i] = byteCharacters.charCodeAt(i);
    }
    const blob = new Blob([new Uint8Array(byteNumbers)], { type: 'application/pdf' });
    this.setPdfFromBlob(blob, `#page=${activePage}&zoom=100,0,${activeY}`);
  }

  private setPdfFromBlob(blob: Blob, urlFragment: string = ''): void {
    this.revokeCurrentPdfUrl();
    const rawUrl = URL.createObjectURL(blob);
    this.rawPdfBlobUrl = rawUrl;
    this.pdfUrl = this.sanitizer.bypassSecurityTrustResourceUrl(`${rawUrl}${urlFragment}`);
  }

  private revokeCurrentPdfUrl(): void {
    if (this.rawPdfBlobUrl) {
      URL.revokeObjectURL(this.rawPdfBlobUrl);
      this.rawPdfBlobUrl = null;
    }
    this.pdfUrl = null;
  }
}
