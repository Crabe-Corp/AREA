import { useEffect, useRef, useState, type FormEvent } from 'react';
import { AppFooter } from '../../components/ui/AppFooter';
import { OrbitBrandMark, ThemeIcon } from '../../components/ui/Icons';
import { LanguageSwitchButton, useI18n } from '../../i18n';
import {
  loginOidcUser,
  loginUser,
  resendVerificationRequest,
  verifyEmailRequest,
} from '../../lib/api/client';
import type { AppRoute, ThemeMode, UserProfileResponse } from '../../types/api';

interface LoginPageProps {
  theme: ThemeMode;
  currentUser: UserProfileResponse | null;
  onToggleTheme: () => void;
  onAuthenticated: (user: UserProfileResponse, note: string) => void;
  onNavigate: (route: AppRoute) => void;
}

export function LoginPage({
  theme,
  currentUser,
  onToggleTheme,
  onAuthenticated,
  onNavigate,
}: LoginPageProps) {
  const { dict, fmt } = useI18n();
  const [email, setEmail] = useState(currentUser?.email ?? 'test@test.fr');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [resending, setResending] = useState(false);
  const errorRef = useRef<HTMLDivElement>(null);
  const [info, setInfo] = useState<string | null>(null);

  // Link from the verification email: /verify-email?token=...
  useEffect(() => {
    if (window.location.pathname !== '/verify-email') return;
    const token = new URLSearchParams(window.location.search).get('token');
    window.history.replaceState(null, '', '/login');
    if (!token) return;
    verifyEmailRequest(token)
      .then(() => setInfo(dict.auth.login.emailVerifiedNote))
      .catch((err: unknown) => setError(err instanceof Error ? err.message : String(err)));
  }, [dict]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (!email.trim().includes('@') || password.length < 1) {
      setError(dict.auth.login.validationError);
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }

    setBusy(true);
    try {
      const result = await loginUser({ email: email.trim(), password });
      onAuthenticated(
        result.user,
        fmt(dict.auth.login.sessionOpenedNote, { name: result.user.name }),
      );
      onNavigate('accueil');
    } catch (err) {
      setError(err instanceof Error ? err.message : dict.auth.login.fallbackError);
      requestAnimationFrame(() => errorRef.current?.focus());
    } finally {
      setBusy(false);
    }
  }

  async function handleOidc(provider: 'github' | 'google') {
    setError(null);
    setBusy(true);
    try {
      const ssoUser = await loginOidcUser(provider);
      onAuthenticated(
        ssoUser,
        fmt(dict.auth.login.oidcConnectedNote, { provider: dict.auth.providers[provider] }),
      );
      onNavigate('accueil');
    } catch (err) {
      setError(err instanceof Error ? err.message : dict.auth.login.fallbackError);
      requestAnimationFrame(() => errorRef.current?.focus());
    } finally {
      setBusy(false);
    }
  }

  async function handleQuickDemo() {
    setError(null);
    setBusy(true);
    try {
      const result = await loginUser({
        email: 'test@test.fr',
        password: 'test123',
      });
      onAuthenticated(result.user, dict.auth.login.demoConnectedNote);
      onNavigate('accueil');
    } catch (err) {
      setError(err instanceof Error ? err.message : dict.auth.login.fallbackError);
      requestAnimationFrame(() => errorRef.current?.focus());
    } finally {
      setBusy(false);
    }
  }

  async function handleResendVerification() {
    if (!email.trim().includes('@')) return;
    setError(null);
    setResending(true);
    try {
      await resendVerificationRequest(email);
      setInfo(fmt(dict.auth.login.verificationResentNote, { email: email.trim() }));
    } catch (err) {
      setError(err instanceof Error ? err.message : dict.auth.login.fallbackError);
    } finally {
      setResending(false);
    }
  }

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
        <section className="auth-card" aria-labelledby="login-heading">
          <h1
            id="login-heading"
            className="section-title"
            style={{ fontSize: 22, marginBottom: 4 }}
          >
            {dict.auth.login.heading}
          </h1>
          <p className="form-hint" style={{ marginBottom: 20 }}>
            {dict.auth.login.subtitle}
          </p>

          <div className="sso-row">
            <button
              type="button"
              className="ghost-btn"
              onClick={() => void handleOidc('github')}
            >
              {dict.auth.providers.github}
            </button>
            <button
              type="button"
              className="ghost-btn"
              onClick={() => void handleOidc('google')}
            >
              {dict.auth.providers.google}
            </button>
          </div>

          <div className="divider-label">{dict.common.or}</div>

          {info && (
            <div role="status" className="notice-banner">
              {info}
            </div>
          )}

          {error && (
            <div ref={errorRef} tabIndex={-1} role="alert" className="error-summary">
              <div>{error}</div>
              {/verif|vérif/i.test(error) && email.trim().includes('@') && (
                <button
                  type="button"
                  className="inline-link"
                  style={{ marginTop: 6 }}
                  disabled={resending}
                  onClick={() => void handleResendVerification()}
                >
                  {resending
                    ? dict.auth.login.resendingVerificationBtn
                    : dict.auth.login.resendVerificationBtn}
                </button>
              )}
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate>
            <div className="form-group">
              <label className="form-label" htmlFor="login-email">
                {dict.auth.login.emailLabel}
              </label>
              <input
                id="login-email"
                type="email"
                className="form-input"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="login-password">
                {dict.auth.login.passwordLabel}
              </label>
              <input
                id="login-password"
                type="password"
                className="form-input"
                autoComplete="current-password"
                placeholder={dict.auth.login.passwordPlaceholder}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            <button
              type="submit"
              className="primary-btn"
              style={{ width: '100%', marginTop: 4 }}
              disabled={busy}
            >
              {busy ? dict.auth.login.submittingBtn : dict.auth.login.submitBtn}
            </button>
          </form>

          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              marginTop: 18,
              fontSize: 12.5,
            }}
          >
            <button
              type="button"
              className="inline-link"
              onClick={() => onNavigate('register')}
            >
              {dict.auth.login.createAccountBtn}
            </button>

            <button
              type="button"
              className="inline-link"
              onClick={() => void handleQuickDemo()}
            >
              {dict.auth.login.demoAccessBtn}
            </button>
          </div>
        </section>
      </main>

      <AppFooter
        currentRoute="login"
        isAuthenticated={Boolean(currentUser)}
        onNavigate={onNavigate}
      />
    </div>
  );
}
