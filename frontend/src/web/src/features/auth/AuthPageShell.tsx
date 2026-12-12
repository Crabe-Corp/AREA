import type { ReactNode, RefObject } from 'react';
import { AppFooter } from '../../components/ui/AppFooter';
import { OrbitBrandMark, ThemeIcon } from '../../components/ui/Icons';
import { LanguageSwitchButton, useI18n } from '../../i18n';
import type { AppRoute, ThemeMode } from '../../types/api';

interface AuthPageShellProps {
  currentRoute: 'login' | 'register';
  headingId: string;
  heading: string;
  subtitle: string;
  theme: ThemeMode;
  isAuthenticated: boolean;
  error: string | null;
  errorAction?: ReactNode;
  info?: string | null;
  infoAction?: ReactNode;
  errorRef: RefObject<HTMLDivElement | null>;
  onToggleTheme: () => void;
  onNavigate: (route: AppRoute) => void;
  onOidc: (provider: 'github' | 'google') => void;
  children: ReactNode;
}

export function AuthPageShell({
  currentRoute,
  headingId,
  heading,
  subtitle,
  theme,
  isAuthenticated,
  error,
  errorAction,
  info,
  infoAction,
  errorRef,
  onToggleTheme,
  onNavigate,
  onOidc,
  children,
}: AuthPageShellProps) {
  const { dict } = useI18n();

  return (
    <div className="auth-shell">
      <header className="auth-topbar">
        <a
          href="/"
          className="brand-link"
          onClick={(e) => {
            e.preventDefault();
            onNavigate('accueil');
          }}
        >
          <span className="brand-mark">
            <OrbitBrandMark size={28} />
          </span>
          <span className="brand-name">{dict.common.brand}</span>
        </a>

        <div className="header-actions">
          <LanguageSwitchButton />
          <button
            type="button"
            className="icon-btn"
            onClick={onToggleTheme}
            aria-label={
              theme === 'light'
                ? dict.auth.themeDarkShortAria
                : dict.auth.themeLightShortAria
            }
          >
            <ThemeIcon dark={theme === 'dark'} />
          </button>
        </div>
      </header>

      <main className="auth-center">
        <section className="auth-card" aria-labelledby={headingId}>
          <h1
            id={headingId}
            className="section-title"
            style={{ fontSize: 22, marginBottom: 4 }}
          >
            {heading}
          </h1>
          <p className="form-hint" style={{ marginBottom: 20 }}>
            {subtitle}
          </p>

          <div className="sso-row">
            <button
              type="button"
              className="ghost-btn"
              onClick={() => onOidc('github')}
            >
              {dict.auth.providers.github}
            </button>
            <button
              type="button"
              className="ghost-btn"
              onClick={() => onOidc('google')}
            >
              {dict.auth.providers.google}
            </button>
          </div>

          <div className="divider-label">{dict.common.or}</div>

          {error && (
            <div ref={errorRef} tabIndex={-1} role="alert" className="error-summary">
              <div>{error}</div>
              {errorAction}
            </div>
          )}

          {info && (
            <div
              role="status"
              className="notice-banner"
              style={{ flexDirection: 'column', alignItems: 'flex-start', gap: 6, marginBottom: 12 }}
            >
              <span>{info}</span>
              {infoAction}
            </div>
          )}

          {children}
        </section>
      </main>

      <AppFooter
        currentRoute={currentRoute}
        isAuthenticated={isAuthenticated}
        onNavigate={onNavigate}
      />
    </div>
  );
}
