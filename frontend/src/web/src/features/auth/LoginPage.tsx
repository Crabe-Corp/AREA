import { useEffect, useRef, useState, type FormEvent } from 'react';
import { useI18n } from '../../i18n';
import {
  loginOidcUser,
  loginUser,
  resendVerificationRequest,
  verifyEmailRequest,
} from '../../lib/api/client';
import type { AppRoute, ThemeMode, UserProfileResponse } from '../../types/api';
import { AuthPageShell } from './AuthPageShell';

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
      if (!ssoUser) return;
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
    <AuthPageShell
      currentRoute="login"
      headingId="login-heading"
      heading={dict.auth.login.heading}
      subtitle={dict.auth.login.subtitle}
      theme={theme}
      isAuthenticated={Boolean(currentUser)}
      error={error}
      errorAction={
        error && /verif|vérif/i.test(error) && email.trim().includes('@') ? (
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
        ) : undefined
      }
      info={info}
      errorRef={errorRef}
      onToggleTheme={onToggleTheme}
      onNavigate={onNavigate}
      onOidc={(provider) => void handleOidc(provider)}
    >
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
    </AuthPageShell>
  );
}
