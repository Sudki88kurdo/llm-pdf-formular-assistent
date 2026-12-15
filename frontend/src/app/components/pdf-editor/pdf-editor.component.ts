import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { SafeResourceUrl } from '@angular/platform-browser';
import { getUiTranslation, UiTranslation } from '../../ui-translations';

@Component({
  selector: 'app-pdf-editor',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="pdf-viewer-wrapper">
      <a *ngIf="rawPdfUrl" [href]="rawPdfUrl" target="_blank" rel="noopener" class="mobile-open-pdf-btn">
        {{ t.mobilePdfOpenBtn }}
      </a>

      <div class="pdf-viewer-container">
        <ng-container *ngIf="pdfUrl">
          <object [data]="pdfUrl" type="application/pdf" class="pdf-object"></object>
        </ng-container>
        <div *ngIf="!pdfUrl" class="placeholder" [attr.dir]="sprache === 'Arabisch' ? 'rtl' : 'ltr'">
          {{ t.pdfWaitPlaceholder }}
        </div>
      </div>
    </div>
  `,
  styleUrls: ['./pdf-editor.component.css']
})
export class PdfEditorComponent {
  @Input() pdfUrl: SafeResourceUrl | null = null;
  @Input() rawPdfUrl: string | null = null;
  @Input() sprache: string = 'Deutsch';

  get t(): UiTranslation {
    return getUiTranslation(this.sprache);
  }
}
