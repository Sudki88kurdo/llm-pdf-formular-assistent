export type HelpProvider = 'local' | 'cloud';

export interface CheckboxOption {
    id: string;
    label: string;
}

export interface HelpMessage {
    role: 'user' | 'assistant';
    content: string;
    provider?: HelpProvider;
    fieldQuestion?: string;
}

export interface Message {
    role: 'user' | 'assistant';
    content: string;
    displayContent?: string;
    fieldId?: string;
    options?: CheckboxOption[];
    multiSelect?: boolean;
    selectedOptions?: string[];
    isEditing?: boolean;
    editValue?: string;
    editSelectedOptions?: string[];
    editError?: string;
    isSystem?: boolean;
}
