import { Injectable, Inject, PLATFORM_ID, NgZone } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { Subject } from 'rxjs';
import { environment } from '../../environments/environment';

@Injectable({
    providedIn: 'root'
})
export class SpeechService {
    private readonly isBrowser: boolean;
    private readonly maxCacheItems = 40;
    public currentSpeakingText: string | null = null;
    public stateChanged$ = new Subject<void>();
    private audio: HTMLAudioElement | null = null;
    private blobUrlCache = new Map<string, Promise<string>>();

    constructor(
        @Inject(PLATFORM_ID) platformId: Object,
        private ngZone: NgZone
    ) {
        this.isBrowser = isPlatformBrowser(platformId);
    }

    /** Ruft die Audiodatei vom Server ab oder liefert eine bereits zwischengespeicherte URL. */
    private getAudioBlobUrl(rawText: string, sprache: string): Promise<string> {
        const key = `${sprache}::${rawText}`;
        const existing = this.blobUrlCache.get(key);
        if (existing) {
            return existing;
        }

        if (this.blobUrlCache.size >= this.maxCacheItems) {
            const oldestKey = this.blobUrlCache.keys().next().value;
            if (oldestKey) {
                const oldestPromise = this.blobUrlCache.get(oldestKey);
                this.blobUrlCache.delete(oldestKey);
                oldestPromise?.then(url => URL.revokeObjectURL(url)).catch(() => { });
            }
        }

        const url = `${environment.apiBaseUrl}/tts?text=${encodeURIComponent(rawText)}&sprache=${encodeURIComponent(sprache)}`;
        const promise = fetch(url)
            .then(res => {
                if (!res.ok) throw new Error('TTS Fehler');
                return res.blob();
            })
            .then(blob => URL.createObjectURL(blob))
            .catch(err => {
                this.blobUrlCache.delete(key);
                throw err;
            });

        this.blobUrlCache.set(key, promise);
        return promise;
    }

    preload(rawText: string, sprache: string = 'Deutsch'): void {
        if (!this.isBrowser || !rawText) return;
        this.getAudioBlobUrl(rawText, sprache).catch(() => { });
    }

    /** Startet die Sprachausgabe für einen Text oder beendet die laufende Wiedergabe. */
    async toggleSpeak(rawText: string, sprache: string = 'Deutsch'): Promise<void> {
        if (!this.isBrowser || !rawText) return;

        if (this.currentSpeakingText === rawText) {
            this.stop();
            return;
        }

        this.stop();

        this.ngZone.run(() => {
            this.currentSpeakingText = rawText;
            this.stateChanged$.next();
        });

        try {
            const blobUrl = await this.getAudioBlobUrl(rawText, sprache);
            if (this.currentSpeakingText !== rawText) return;

            this.audio = new Audio(blobUrl);
            this.audio.onended = () => this.resetState();
            this.audio.onerror = () => this.resetState();

            await this.audio.play();
        } catch {
            this.resetState();
        }
    }

    stop(): void {
        if (this.audio) {
            this.audio.pause();
            this.audio.currentTime = 0;
            this.audio = null;
        }
        this.resetState();
    }

    clearCache(): void {
        this.stop();
        if (!this.isBrowser) return;

        for (const promise of this.blobUrlCache.values()) {
            promise.then(url => URL.revokeObjectURL(url)).catch(() => { });
        }
        this.blobUrlCache.clear();
    }

    private resetState(): void {
        this.ngZone.run(() => {
            if (this.currentSpeakingText !== null) {
                this.currentSpeakingText = null;
                this.stateChanged$.next();
            }
        });
    }

    isSpeaking(rawText: string): boolean {
        return this.currentSpeakingText === rawText;
    }
}
