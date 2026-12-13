import { Component, input } from '@angular/core';

export type IconKind =
  | 'accueil'
  | 'routines'
  | 'explorer'
  | 'services'
  | 'pin'
  | 'mail'
  | 'cloud'
  | 'code'
  | 'music'
  | 'sparkles'
  | 'bell'
  | 'plus'
  | 'arrow'
  | 'check';

@Component({
  selector: 'app-icon',
  template: `
    @switch (name()) {
      @case ('accueil') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M3.5 10.5L12 3.5l8.5 7V20a1 1 0 0 1-1 1h-5.2v-5.5H9.7V21H4.5a1 1 0 0 1-1-1v-9.5z" />
        </svg>
      }
      @case ('routines') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="6.5" cy="6.5" r="2.5" />
          <circle cx="17.5" cy="17.5" r="2.5" />
          <path d="M6.5 9v5.5a3 3 0 0 0 3 3H15" />
          <path d="M17 4.5v5M14.5 7h5" />
        </svg>
      }
      @case ('explorer') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="8.8" />
          <polygon points="15.2,8.8 13.3,13.3 8.8,15.2 10.7,10.7" />
        </svg>
      }
      @case ('services') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect x="3.5" y="3.5" width="6.8" height="6.8" rx="1.8" />
          <rect x="13.7" y="3.5" width="6.8" height="6.8" rx="1.8" />
          <rect x="3.5" y="13.7" width="6.8" height="6.8" rx="1.8" />
          <rect x="13.7" y="13.7" width="6.8" height="6.8" rx="1.8" />
        </svg>
      }
      @case ('pin') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M12 21s6.5-5.6 6.5-11A6.5 6.5 0 0 0 5.5 10c0 5.4 6.5 11 6.5 11z" />
          <circle cx="12" cy="10" r="2.3" />
        </svg>
      }
      @case ('mail') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect x="3.5" y="5.5" width="17" height="13" rx="2.5" />
          <path d="M4.5 7l7.5 5.5L19.5 7" />
        </svg>
      }
      @case ('cloud') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M17.5 18H7a4.5 4.5 0 0 1-.4-8.98A6 6 0 0 1 18 10.5a3.75 3.75 0 0 1-.5 7.5z" />
        </svg>
      }
      @case ('code') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <polyline points="8 8 4 12 8 16" />
          <polyline points="16 8 20 12 16 16" />
          <line x1="13.5" y1="6" x2="10.5" y2="18" />
        </svg>
      }
      @case ('music') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M9 18V6l10-2v12" />
          <circle cx="6.5" cy="18" r="2.5" />
          <circle cx="16.5" cy="16" r="2.5" />
        </svg>
      }
      @case ('sparkles') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z" />
          <path d="M18.5 16l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2z" />
        </svg>
      }
      @case ('bell') {
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M18 8.5a6 6 0 0 0-12 0c0 6.5-2.5 8-2.5 8h17s-2.5-1.5-2.5-8" />
          <path d="M13.8 20a2 2 0 0 1-3.6 0" />
        </svg>
      }
      @case ('plus') {
        <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true">
          <path d="M12 5v14M5 12h14" />
        </svg>
      }
      @case ('arrow') {
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M4 12h15M13 6l6 6-6 6" />
        </svg>
      }
      @case ('check') {
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <polyline points="5 12.5 9.8 17 19 7.5" />
        </svg>
      }
    }
  `,
})
export class IconComponent {
  readonly name = input.required<IconKind>();
}
