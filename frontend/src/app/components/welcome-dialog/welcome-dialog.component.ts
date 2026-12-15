import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Language } from '../../models/form.model';
import { getUiTranslation, UiTranslation } from '../../ui-translations';

@Component({
  selector: 'app-welcome-dialog',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './welcome-dialog.component.html',
  styleUrls: ['./welcome-dialog.component.css']
})
export class WelcomeDialogComponent {
  @Input() visible: boolean = false;
  @Input() sprache: Language = 'Deutsch';

  @Output() spracheChange = new EventEmitter<Language>();
  @Output() close = new EventEmitter<void>();

  readonly sprachen: Language[] = ['Deutsch', 'Arabisch', 'Türkisch', 'Englisch'];

  get t(): UiTranslation {
    return getUiTranslation(this.sprache);
  }

  selectLanguage(lang: Language): void {
    this.sprache = lang;
    this.spracheChange.emit(lang);
  }
}
