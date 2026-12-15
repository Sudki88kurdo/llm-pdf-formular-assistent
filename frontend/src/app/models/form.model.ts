import { CheckboxOption } from './chat.model';

export type Language = 'Deutsch' | 'Arabisch' | 'Türkisch' | 'Englisch';

export interface FormField {
    id: string;
    semanticName: string;
    value: string | null;
    type?: string;
    page?: number;
    required?: boolean;
}

export interface SessionResponse {
    session_id?: string;
    filename?: string;
    is_complete: boolean;
    fields: FormField[];
    intro?: string;
    reply: string;
    pdf_base64: string | null;
    active_page?: number;
    active_y?: number;
    current_field_id?: string;
    options?: CheckboxOption[] | null;
    multi_select?: boolean;
}

export interface UpdateFieldResponse {
    valid: boolean;
    error: string | null;
    fields: FormField[];
    is_complete?: boolean;
    is_block_update?: boolean;
    needs_next_question?: boolean;
    reply?: string;
    current_field_id?: string;
    options?: CheckboxOption[] | null;
    multi_select?: boolean;
    pdf_base64?: string | null;
    active_page?: number;
    active_y?: number;
}

export interface FocusFieldResponse {
    pdf_base64: string;
    active_page: number;
    active_y: number;
}

export interface HelpResponse {
    reply: string;
    provider: 'local' | 'cloud';
}
