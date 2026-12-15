import {
    Component,
    Input,
    Output,
    EventEmitter,
    ChangeDetectorRef,
    OnInit,
    OnDestroy,
    ViewChild,
    ElementRef,
    AfterViewInit,
    AfterViewChecked
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Subscription } from 'rxjs';
import { ApiService } from '../../services/api.service';
import { HelpMessage, HelpProvider } from '../../models/chat.model';
import { SpeechService } from '../../services/speech.service';
import { getUiTranslation, UiTranslation } from '../../ui-translations';

@Component({
    selector: 'app-mini-chat',
    standalone: true,
    imports: [CommonModule, FormsModule],
    templateUrl: './mini-chat.component.html',
    styleUrls: ['./mini-chat.component.css']
})
export class MiniChatComponent implements OnInit, OnDestroy, AfterViewInit, AfterViewChecked {
    @Input() sessionId: string = '';
    @Input() fieldId: string = '';
    @Input() fieldQuestion: string = '';
    @Input() sprache: string = 'Deutsch';
    @Input() selectedProvider: HelpProvider = 'local';
    @Input() localMessages: HelpMessage[] = [];
    @Input() cloudMessages: HelpMessage[] = [];

    @Output() selectedProviderChange = new EventEmitter<HelpProvider>();
    @Output() close = new EventEmitter<void>();

    @ViewChild('miniScrollContainer') private miniScrollContainer?: ElementRef;
    @ViewChild('miniInput') private miniInput?: ElementRef;

    questionInput: string = '';
    loadingProvider: HelpProvider | null = null;
    private speechSub?: Subscription;

    private lastMsgCount: number = 0;
    private lastLoadingState: boolean = false;

    constructor(
        private apiService: ApiService,
        private cdr: ChangeDetectorRef,
        public speechService: SpeechService
    ) { }

    get t(): UiTranslation {
        return getUiTranslation(this.sprache);
    }

    get activeMessages(): HelpMessage[] {
        return this.selectedProvider === 'local' ? this.localMessages : this.cloudMessages;
    }

    get isLoading(): boolean {
        return this.loadingProvider === this.selectedProvider;
    }

    ngOnInit(): void {
        this.speechSub = this.speechService.stateChanged$.subscribe(() => {
            this.cdr.detectChanges();
        });
    }

    ngAfterViewInit(): void {
        this.focusMiniInput();
    }

    ngAfterViewChecked(): void {
        if (
            this.activeMessages.length !== this.lastMsgCount ||
            this.isLoading !== this.lastLoadingState
        ) {
            this.lastMsgCount = this.activeMessages.length;
            this.lastLoadingState = this.isLoading;
            this.scrollMiniToBottom();
        }
    }

    ngOnDestroy(): void {
        this.speechSub?.unsubscribe();
    }

    selectProvider(provider: HelpProvider): void {
        if (this.selectedProvider === provider) return;
        this.selectedProvider = provider;
        this.selectedProviderChange.emit(provider);
        this.lastMsgCount = -1;
        this.cdr.markForCheck();
        this.scrollMiniToBottom();
        this.focusMiniInput();
    }

    shouldShowFieldContext(index: number): boolean {
        const msg = this.activeMessages[index];
        if (msg?.role !== 'user' || !msg.fieldQuestion) return false;
        for (let i = index - 1; i >= 0; i--) {
            if (this.activeMessages[i].role === 'user') {
                return this.activeMessages[i].fieldQuestion !== msg.fieldQuestion;
            }
        }
        return true;
    }

    scrollMiniToBottom(): void {
        setTimeout(() => {
            if (this.miniScrollContainer?.nativeElement) {
                const el = this.miniScrollContainer.nativeElement;
                if (typeof el.scrollTo === 'function') {
                    el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
                }
            }
        }, 50);
    }

    focusMiniInput(): void {
        setTimeout(() => {
            if (this.miniInput?.nativeElement) {
                this.miniInput.nativeElement.focus({ preventScroll: true });
            }
        }, 80);
    }

    /** Sendet eine Verständnisfrage zum geklickten Feld getrennt im lokalen oder Cloud-Verlauf. */
    sendQuestion(): void {
        const q = this.questionInput.trim();
        if (!q || this.loadingProvider || !this.sessionId || !this.fieldId) return;

        const provider = this.selectedProvider;
        const targetList = this.activeMessages;

        targetList.push({
            role: 'user',
            content: q,
            provider,
            fieldQuestion: this.fieldQuestion || undefined
        });
        this.questionInput = '';
        this.loadingProvider = provider;
        this.cdr.detectChanges();
        this.scrollMiniToBottom();

        this.apiService
            .askHelp(this.sessionId, this.fieldId, q, this.sprache, provider)
            .subscribe({
                next: (res) => {
                    targetList.push({
                        role: 'assistant',
                        content: res.reply,
                        provider: res.provider === 'cloud' ? 'cloud' : 'local'
                    });
                    this.loadingProvider = null;
                    this.cdr.detectChanges();
                    this.scrollMiniToBottom();
                    this.focusMiniInput();
                },
                error: () => {
                    targetList.push({
                        role: 'assistant',
                        content: this.t.miniError,
                        provider
                    });
                    this.loadingProvider = null;
                    this.cdr.detectChanges();
                    this.scrollMiniToBottom();
                    this.focusMiniInput();
                }
            });
    }
}
