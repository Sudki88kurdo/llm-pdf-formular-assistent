import {
    Component,
    Input,
    Output,
    EventEmitter,
    ViewChild,
    ElementRef,
    ChangeDetectorRef,
    OnInit,
    OnChanges,
    SimpleChanges,
    OnDestroy,
    AfterViewChecked
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Subscription } from 'rxjs';

import { CheckboxOption, HelpMessage, HelpProvider, Message } from '../../models/chat.model';
import { FormField } from '../../models/form.model';
import { MiniChatComponent } from '../mini-chat/mini-chat.component';
import { ApiService } from '../../services/api.service';
import { SpeechService } from '../../services/speech.service';
import { getUiTranslation, UiTranslation } from '../../ui-translations';

export interface ChatSessionUpdate {
    fields?: FormField[];
    is_complete?: boolean;
    pdf_base64?: string | null;
    active_page?: number;
    active_y?: number;
}

@Component({
    selector: 'app-chat',
    standalone: true,
    imports: [CommonModule, FormsModule, MiniChatComponent],
    templateUrl: './chat.component.html',
    styleUrls: ['./chat.component.css']
})
export class ChatComponent implements OnInit, OnChanges, OnDestroy, AfterViewChecked {
    @Input() messages: Message[] = [];
    @Input() fields: FormField[] = [];
    @Input() isLoading: boolean = false;
    @Input() isFormComplete: boolean = false;
    @Input() sessionId: string = '';
    @Input() sprache: string = 'Deutsch';

    @Output() isLoadingChange = new EventEmitter<boolean>();
    @Output() sessionUpdate = new EventEmitter<ChatSessionUpdate>();

    userInput: string = '';
    hoveredHelpMsg: Message | null = null;
    activeHelpMsg: Message | null = null;
    helpProvider: HelpProvider = 'local';
    localHelpMessages: HelpMessage[] = [];
    cloudHelpMessages: HelpMessage[] = [];

    private speechSub?: Subscription;
    private lastMessageCount: number = 0;
    private lastLoadingState: boolean = false;

    @ViewChild('scrollContainer') private scrollContainer!: ElementRef;
    @ViewChild('chatInput') chatInput!: ElementRef;

    constructor(
        private apiService: ApiService,
        public speechService: SpeechService,
        private cdr: ChangeDetectorRef
    ) { }

    get t(): UiTranslation {
        return getUiTranslation(this.sprache);
    }

    get totalFields(): number {
        return this.fields?.length || 0;
    }

    get completedFields(): number {
        return this.fields?.filter(f => f.value !== null && f.value !== undefined).length || 0;
    }

    get progressPercent(): number {
        return this.totalFields > 0 ? Math.round((this.completedFields / this.totalFields) * 100) : 0;
    }

    get activeMultiSelectMsg(): Message | null {
        const last = this.messages?.[this.messages.length - 1];
        if (last?.role === 'assistant' && last.multiSelect && (last.selectedOptions?.length || 0) > 0) {
            return last;
        }
        return null;
    }

    get canSend(): boolean {
        return !this.isLoading && !this.isFormComplete && !this.activeHelpMsg
            && (!!this.userInput.trim() || !!this.activeMultiSelectMsg);
    }

    get inputPlaceholderText(): string {
        if (this.isFormComplete) return this.t.completedInputPlaceholder;
        if (this.activeHelpMsg) return this.t.helpOpenInputPlaceholder;
        return this.t.inputPlaceholder;
    }

    ngOnInit(): void {
        this.speechSub = this.speechService.stateChanged$.subscribe(() => {
            this.cdr.detectChanges();
        });
    }

    ngOnChanges(changes: SimpleChanges): void {
        if (changes['sessionId'] && !changes['sessionId'].firstChange) {
            this.activeHelpMsg = null;
            this.helpProvider = 'local';
            this.localHelpMessages = [];
            this.cloudHelpMessages = [];
        }
    }

    ngOnDestroy(): void {
        this.speechSub?.unsubscribe();
        this.speechService.stop();
    }

    ngAfterViewChecked(): void {
        const loadingFinished = this.lastLoadingState && !this.isLoading;
        if (this.messages.length !== this.lastMessageCount || this.isLoading !== this.lastLoadingState) {
            this.lastMessageCount = this.messages.length;
            this.lastLoadingState = this.isLoading;
            this.scrollToBottom();
        }
        if (loadingFinished) {
            this.focusInput();
        }
    }

    getAssistantHtml(msg: Message): string {
        if (!msg.displayContent) {
            msg.displayContent = this.formatMarkdown(msg.content);
        }
        return msg.displayContent;
    }

    /** Wandelt Auszeichnungen sicher in HTML um und hebt das Pflichtfeld-Sternchen rot hervor. */
    formatMarkdown(text: string): string {
        if (!text) return '';
        const escaped = text
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');

        return escaped
            .replace(/\n---\n/g, '<hr class="chat-divider">')
            .replace(/\n/g, '<br>')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/(?<!^)(?<!<br>)[ \t]*\*[ \t]*(?=<br>|$)/g, ' <span class="required-star">*</span>');
    }

    senden(): void {
        if (this.isLoading || this.isFormComplete || this.activeHelpMsg) return;
        const text = this.userInput.trim();
        if (text) {
            const lastAi = [...this.messages].reverse().find(m => m.role === 'assistant' && m.fieldId);
            const lower = text.toLowerCase();
            const matchedIds = lastAi?.options
                ?.filter(o => o.label.trim().toLowerCase() === lower || o.id.trim().toLowerCase() === lower)
                .map(o => o.id);
            this.userInput = '';
            this.submitAnswer(text, text, matchedIds);
            return;
        }
        if (this.activeMultiSelectMsg) {
            this.confirmMultiSelect(this.activeMultiSelectMsg);
        }
    }

    ueberspringen(): void {
        if (this.isLoading || this.isFormComplete || this.activeHelpMsg) return;
        this.userInput = '';
        this.submitAnswer(' ', this.t.skipped, []);
    }

    onKeydown(event: KeyboardEvent): void {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            this.senden();
        }
    }

    onSelectOption(msg: Message, opt: CheckboxOption): void {
        if (this.isLoading) return;
        if (!msg.multiSelect) {
            this.submitAnswer(`__CBSELECT__:${opt.id}||${opt.label}`, opt.label, [opt.id]);
            return;
        }
        msg.selectedOptions ??= [];
        const idx = msg.selectedOptions.indexOf(opt.id);
        if (idx >= 0) {
            msg.selectedOptions.splice(idx, 1);
        } else {
            msg.selectedOptions.push(opt.id);
        }
    }

    confirmMultiSelect(msg: Message): void {
        if (this.isLoading || !msg.options || !msg.selectedOptions?.length) return;
        const labels = msg.options.filter(o => msg.selectedOptions!.includes(o.id)).map(o => o.label).join(', ');
        const ids = msg.selectedOptions.join(',');
        this.submitAnswer(`__CBSELECT__:${ids}||${labels}`, labels, [...msg.selectedOptions]);
    }

    /** Sendet die Antwort an den Server und übernimmt die nächste Frage in den Verlauf. */
    private submitAnswer(payload: string, displayText: string, selectedIds?: string[]): void {
        if (this.isLoading || !this.sessionId) return;
        this.activeHelpMsg = null;
        const lastAi = [...this.messages].reverse().find(m => m.role === 'assistant' && m.fieldId);
        const fieldId = lastAi?.fieldId;

        const userMsg: Message = {
            role: 'user',
            content: payload === ' ' ? ' ' : displayText,
            displayContent: displayText,
            fieldId,
            options: lastAi?.options?.map(o => ({ ...o })),
            multiSelect: lastAi?.multiSelect,
            selectedOptions: selectedIds
        };
        this.messages.push(userMsg);
        this.setLoading(true);
        this.scrollToBottom();

        this.apiService.sendChat(this.sessionId, payload, this.sprache).subscribe({
            next: (res) => {
                if (fieldId && res.current_field_id === fieldId) {
                    userMsg.fieldId = undefined;
                    userMsg.options = undefined;
                }
                this.pushAssistantMsg(res.reply, res.current_field_id, res.options || undefined, !!res.multi_select);
                this.speechService.preload(res.reply, this.sprache);
                this.setLoading(false);
                this.sessionUpdate.emit(res);
                this.focusInput();
            },
            error: () => {
                this.pushAssistantMsg(this.t.connError, undefined, undefined, false, true);
                this.setLoading(false);
            }
        });
    }

    startEdit(msg: Message): void {
        if (msg.role !== 'user' || !msg.fieldId || msg.isEditing) return;
        msg.editError = undefined;
        if (msg.options?.length) {
            msg.editSelectedOptions = [...(msg.selectedOptions || [])];
        } else {
            msg.editValue = msg.content === ' ' || msg.content === this.t.skipped ? '' : msg.content.trim();
        }
        msg.isEditing = true;
        this.focusFieldInPdf(msg.fieldId);
    }

    isOptionSelected(msg: Message, optionId: string): boolean {
        return !!msg.selectedOptions?.includes(optionId);
    }

    isEditOptionSelected(msg: Message, optionId: string): boolean {
        return !!msg.editSelectedOptions?.includes(optionId);
    }

    toggleEditOption(msg: Message, optionId: string): void {
        msg.editSelectedOptions ??= [];
        if (!msg.multiSelect) {
            msg.editSelectedOptions = msg.editSelectedOptions.includes(optionId) ? [] : [optionId];
            return;
        }
        const idx = msg.editSelectedOptions.indexOf(optionId);
        if (idx >= 0) {
            msg.editSelectedOptions.splice(idx, 1);
        } else {
            msg.editSelectedOptions.push(optionId);
        }
    }

    /** Speichert die korrigierte Antwort auf dem Server und aktualisiert bei Bedarf abhängige Folgefragen. */
    saveEdit(msg: Message): void {
        if (!msg.isEditing || !this.sessionId || !msg.fieldId) return;
        msg.editError = undefined;

        const isOptionGroup = !!msg.options?.length;
        const cleanVal = (msg.editValue || '').trim();
        const payload = isOptionGroup
            ? (msg.editSelectedOptions?.length ? `__CBSELECT__:${msg.editSelectedOptions.join(',')}` : '')
            : cleanVal;

        this.apiService.updateField(this.sessionId, msg.fieldId, payload).subscribe({
            next: (res) => {
                if (res.valid === false && res.error) {
                    msg.editError = this.formatMarkdown(res.error);
                    this.cdr.detectChanges();
                    return;
                }

                msg.isEditing = false;
                if (isOptionGroup && msg.options) {
                    const gewaehlt = [...(msg.editSelectedOptions || [])];
                    msg.selectedOptions = gewaehlt;
                    const labels = msg.options.filter(o => gewaehlt.includes(o.id)).map(o => o.label);
                    const display = labels.length ? labels.join(', ') : this.t.skipped;
                    msg.content = labels.length ? display : ' ';
                    msg.displayContent = display;
                } else {
                    msg.content = cleanVal || ' ';
                    msg.displayContent = cleanVal || this.t.skipped;
                }
                msg.editSelectedOptions = undefined;

                if ((res.is_block_update || res.needs_next_question) && res.reply) {
                    if (this.messages[this.messages.length - 1]?.role === 'assistant') {
                        this.messages.pop();
                    }
                    this.pushAssistantMsg(res.reply, res.current_field_id, res.options || undefined, !!res.multi_select);
                    this.speechService.preload(res.reply, this.sprache);
                }

                this.sessionUpdate.emit(res);
                this.cdr.detectChanges();
            },
            error: () => {
                msg.editError = this.formatMarkdown(this.t.editErrorGeneric);
                this.cdr.detectChanges();
            }
        });
    }

    cancelEdit(msg: Message, event: Event): void {
        event.stopPropagation();
        msg.isEditing = false;
        msg.editError = undefined;
        msg.editSelectedOptions = undefined;
        this.focusFieldInPdf(null);
    }

    toggleHelp(msg: Message): void {
        this.hoveredHelpMsg = null;
        if (this.activeHelpMsg === msg) {
            this.closeHelp();
            return;
        }
        this.activeHelpMsg = msg;
        setTimeout(() => this.scrollMiniChatIntoView(), 60);
    }

    private scrollMiniChatIntoView(): void {
        const container = this.scrollContainer?.nativeElement as HTMLElement | undefined;
        const wrapperEl = container?.querySelector('app-mini-chat')?.closest('.msg-wrapper') as HTMLElement | null;
        if (!container || !wrapperEl || typeof container.scrollTo !== 'function') return;

        const cRect = container.getBoundingClientRect();
        const wRect = wrapperEl.getBoundingClientRect();
        if (wRect.top >= cRect.top + 8 && wRect.bottom <= cRect.bottom - 8) return;

        const relTop = wRect.top - cRect.top + container.scrollTop;
        const targetTop = wRect.height <= container.clientHeight - 16
            ? Math.max(0, relTop - 10)
            : Math.max(0, relTop + wRect.height - container.clientHeight + 12);
        container.scrollTo({ top: targetTop, behavior: 'smooth' });
    }

    closeHelp(): void {
        this.activeHelpMsg = null;
        this.focusInput();
    }

    getHelpFieldQuestion(msg: Message): string {
        const teil = (msg.content || '').split('\n---\n').pop() || '';
        const zeilen = teil.replace(/\*\*/g, '').split('\n').map(z => z.trim()).filter(Boolean);
        return zeilen[zeilen.length - 1] || '';
    }

    focusInput(): void {
        if (this.isFormComplete) return;
        setTimeout(() => this.chatInput?.nativeElement?.focus(), 80);
    }

    scrollToBottom(): void {
        setTimeout(() => {
            const el = this.scrollContainer?.nativeElement;
            if (!el) return;
            if (typeof el.scrollTo === 'function') {
                el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
            } else {
                el.scrollTop = el.scrollHeight;
            }
        }, 60);
    }

    private focusFieldInPdf(fieldId: string | null): void {
        if (!this.sessionId) return;
        this.apiService.focusField(this.sessionId, fieldId).subscribe({
            next: (res) => this.sessionUpdate.emit(res),
            error: () => { }
        });
    }

    private pushAssistantMsg(
        text: string,
        fieldId?: string,
        options?: CheckboxOption[],
        multiSelect = false,
        isSystem = false
    ): void {
        this.messages.push({
            role: 'assistant',
            content: text,
            displayContent: this.formatMarkdown(text),
            fieldId,
            options,
            multiSelect,
            selectedOptions: [],
            isSystem
        });
    }

    private setLoading(val: boolean): void {
        this.isLoading = val;
        this.isLoadingChange.emit(val);
        this.cdr.detectChanges();
    }
}
