import {
    Component,
    Input,
    Output,
    EventEmitter,
    OnInit,
    OnChanges,
    OnDestroy,
    SimpleChanges,
    ChangeDetectorRef,
    Inject,
    PLATFORM_ID
} from '@angular/core';
import { CommonModule, isPlatformBrowser } from '@angular/common';
import { getUiTranslation, UiTranslation } from '../../ui-translations';

@Component({
    selector: 'app-navbar',
    standalone: true,
    imports: [CommonModule],
    templateUrl: './navbar.component.html',
    styleUrls: ['./navbar.component.css']
})
export class NavbarComponent implements OnInit, OnChanges, OnDestroy {
    private static readonly DEFAULT_TTL_SECONDS = 7200;
    private static readonly THEME_STORAGE_KEY = 'formular_assistent_theme';

    @Input() phase: 'SETUP' | 'CHAT' = 'SETUP';
    @Input() isFormComplete: boolean = false;
    @Input() sprache: string = 'Deutsch';
    @Input() sessionExpiresAt: number | null = null;

    @Output() reset = new EventEmitter<void>();
    @Output() save = new EventEmitter<void>();

    showModal: boolean = false;
    isDarkMode: boolean = true;
    isTimerHovered: boolean = false;
    remainingSeconds: number = NavbarComponent.DEFAULT_TTL_SECONDS;

    private timerInterval: ReturnType<typeof setInterval> | null = null;

    constructor(
        @Inject(PLATFORM_ID) private platformId: Object,
        private cdr: ChangeDetectorRef
    ) { }

    get t(): UiTranslation {
        return getUiTranslation(this.sprache);
    }

    get guideSteps(): { title: string; text: string }[] {
        return [
            { title: this.t.step1Title, text: this.t.step1Text },
            { title: this.t.step2Title, text: this.t.step2Text },
            { title: this.t.step3Title, text: this.t.step3Text },
            { title: this.t.step4Title, text: this.t.step4Text },
            { title: this.t.step5Title, text: this.t.step5Text },
            { title: this.t.step6Title, text: this.t.step6Text }
        ];
    }

    get formattedTime(): string {
        const hrs = Math.floor(this.remainingSeconds / 3600);
        const mins = Math.floor((this.remainingSeconds % 3600) / 60);
        const secs = this.remainingSeconds % 60;
        const pad = (n: number) => String(n).padStart(2, '0');
        return `${pad(hrs)}:${pad(mins)}:${pad(secs)}`;
    }

    get sessionTooltipText(): string {
        if (this.remainingSeconds <= 0) {
            return this.t.sessionTimerExpired;
        }
        return this.t.sessionTimerHover.replace('{time}', this.formattedTime);
    }

    ngOnInit(): void {
        this.loadSavedTheme();
        this.applyTheme();
        this.syncSessionTimer();
    }

    ngOnChanges(changes: SimpleChanges): void {
        if (changes['phase'] || changes['sessionExpiresAt']) {
            this.syncSessionTimer();
        }
    }

    ngOnDestroy(): void {
        this.stopTimer();
    }

    toggleDarkMode(): void {
        this.isDarkMode = !this.isDarkMode;
        this.applyTheme();
        if (!isPlatformBrowser(this.platformId)) return;
        try {
            window.localStorage.setItem(NavbarComponent.THEME_STORAGE_KEY, this.isDarkMode ? 'dark' : 'light');
        } catch { }
    }

    private loadSavedTheme(): void {
        if (!isPlatformBrowser(this.platformId)) return;
        try {
            const saved = window.localStorage.getItem(NavbarComponent.THEME_STORAGE_KEY);
            if (saved === 'light' || saved === 'dark') {
                this.isDarkMode = saved === 'dark';
            }
        } catch { }
    }

    private applyTheme(): void {
        if (!isPlatformBrowser(this.platformId)) return;
        document.body.classList.toggle('dark-theme', this.isDarkMode);
    }

    /** Startet oder beendet den Sekundenzähler abhängig von der aktiven Sitzung. */
    private syncSessionTimer(): void {
        if (this.phase !== 'CHAT' || !this.sessionExpiresAt) {
            this.stopTimer();
            this.remainingSeconds = NavbarComponent.DEFAULT_TTL_SECONDS;
            return;
        }

        this.updateRemainingSeconds();
        if (!isPlatformBrowser(this.platformId) || this.timerInterval) return;

        this.timerInterval = setInterval(() => {
            this.updateRemainingSeconds();
        }, 1000);
    }

    private updateRemainingSeconds(): void {
        if (!this.sessionExpiresAt) return;
        const diff = Math.max(0, Math.floor((this.sessionExpiresAt - Date.now()) / 1000));
        this.remainingSeconds = diff;
        if (diff === 0) {
            this.stopTimer();
        }
        this.cdr.markForCheck();
    }

    private stopTimer(): void {
        if (this.timerInterval) {
            clearInterval(this.timerInterval);
            this.timerInterval = null;
        }
    }

    openModal(): void {
        this.showModal = true;
    }

    closeModal(): void {
        this.showModal = false;
    }
}
