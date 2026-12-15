import { Component, Input, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { getUiTranslation, UiTranslation } from '../../ui-translations';

@Component({
  selector: 'app-start-dialog',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './start-dialog.component.html',
  styleUrls: ['./start-dialog.component.css']
})
export class StartDialogComponent {
  @Input() visible: boolean = false;
  @Input() isLoading: boolean = false;
  @Input() sprache: string = 'Deutsch';

  @Output() close = new EventEmitter<void>();
  @Output() openGuide = new EventEmitter<void>();

  get t(): UiTranslation {
    return getUiTranslation(this.sprache);
  }
}
