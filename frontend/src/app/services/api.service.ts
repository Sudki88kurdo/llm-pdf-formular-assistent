import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';
import {
    FocusFieldResponse,
    HelpResponse,
    SessionResponse,
    UpdateFieldResponse
} from '../models/form.model';

@Injectable({
    providedIn: 'root'
})
export class ApiService {
    private readonly baseUrl = environment.apiBaseUrl;

    constructor(private http: HttpClient) { }

    uploadPdfAndStartSession(file: File, sprache: string): Observable<SessionResponse> {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('sprache', sprache);

        return this.http.post<SessionResponse>(`${this.baseUrl}/upload`, formData);
    }

    sendChat(sessionId: string, message: string, sprache: string): Observable<SessionResponse> {
        return this.http.post<SessionResponse>(`${this.baseUrl}/chat`, {
            session_id: sessionId,
            message,
            sprache
        });
    }

    downloadFilledPdf(sessionId: string): Observable<Blob> {
        return this.http.get(`${this.baseUrl}/download/${sessionId}`, {
            responseType: 'blob'
        });
    }

    askHelp(
        sessionId: string,
        fieldId: string,
        question: string,
        sprache: string,
        provider: 'local' | 'cloud'
    ): Observable<HelpResponse> {
        return this.http.post<HelpResponse>(`${this.baseUrl}/help`, {
            session_id: sessionId,
            field_id: fieldId,
            question,
            sprache,
            provider
        });
    }

    updateField(sessionId: string, fieldId: string, newValue: string): Observable<UpdateFieldResponse> {
        return this.http.put<UpdateFieldResponse>(`${this.baseUrl}/update-field`, {
            session_id: sessionId,
            field_id: fieldId,
            new_value: newValue
        });
    }

    focusField(sessionId: string, fieldId: string | null): Observable<FocusFieldResponse> {
        return this.http.post<FocusFieldResponse>(`${this.baseUrl}/focus-field`, {
            session_id: sessionId,
            field_id: fieldId
        });
    }

    deleteSession(sessionId: string): Observable<{ deleted: boolean }> {
        return this.http.delete<{ deleted: boolean }>(`${this.baseUrl}/session/${sessionId}`);
    }
}
