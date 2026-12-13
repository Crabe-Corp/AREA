import { useRef, useState, type FormEvent } from 'react';
import { useI18n } from '../../i18n';
import {
  loginOidcUser,
  registerUser,
  resendVerificationRequest,
} from '../../lib/api/client';
import type { AppRoute, ThemeMode, UserProfileResponse } from '../../types/api';
import { AuthPageShell } from './AuthPageShell';

interface RegisterPageProps {
  theme: ThemeMode;
  currentUser: UserProfileResponse | null;
  onToggleTheme: () => void;
  onAuthenticated: (user: UserProfileResponse, note: string) => void;
  onNavigate: (route: AppRoute) => void;
}

export function RegisterPage({
  theme,
  currentUser,
  onToggleTheme,
  onAuthenticated,
  onNavigate,
}: RegisterPageProps) {
  const { dict, locale, fmt } = useI18n();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [resending, setResending] = useState(false);
  const errorRef = useRef<HTMLDivElement>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (name.trim().length < 2 || !email.trim().includes('@')) {
      setError(dict.auth.register.nameEmailError);
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }
    if (password.length < 8) {
      setError(dict.auth.register.passwordError);
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }
    if (!acceptedTerms) {
      setError(dict.auth.register.termsError);
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }

    setBusy(true);
    try {
      const result = await registerUser({
        name: name.trim(),
        email: email.trim(),
        password,
        locale,
      });
      if (!result.user) {
        setInfo(fmt(dict.auth.register.checkEmailNote, { email: email.trim() }));
        return;
      }
      onAuthenticated(
        result.user,
        fmt(dict.auth.register.accountCreatedNote, { name: result.user.name }),
      );
      onNavigate('accueil');
    } catch (err) {
      setError(err instanceof Error ? err.message : dict.auth.register.fallbackError);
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
        fmt(dict.auth.register.oidcRegisteredNote, { provider: dict.auth.providers[provider] }),
      );
      onNavigate('accueil');
    } catch (err) {
      setError(err instanceof Error ? err.message : dict.auth.register.fallbackError);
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
      setInfo(fmt(dict.auth.register.verificationResentNote, { email: email.trim() }));
    } catch (err) {
      setError(err instanceof Error ? err.message : dict.auth.register.fallbackError);
    } finally {
      setResending(false);
    }
  }

  return (
    <AuthPageShell
      currentRoute="register"
      headingId="register-heading"
      heading={dict.auth.register.heading}
      subtitle={dict.auth.register.subtitle}
      theme={theme}
      isAuthenticated={Boolean(currentUser)}
      error={error}
      info={info}
      infoAction={
        info ? (
          <button
            type="button"
            className="inline-link"
            disabled={resending}
            onClick={() => void handleResendVerification()}
          >
            {resending
              ? dict.auth.register.resendingVerificationBtn
              : dict.auth.register.resendVerificationBtn}
          </button>
        ) : undefined
      }
      errorRef={errorRef}
      onToggleTheme={onToggleTheme}
      onNavigate={onNavigate}
      onOidc={(provider) => void handleOidc(provider)}
    >
      <form onSubmit={handleSubmit} noValidate>
        <div className="form-group">
          <label className="form-label" htmlFor="reg-name">
            {dict.auth.register.firstNameLabel}
          </label>
          <input
            id="reg-name"
            className="form-input"
            autoComplete="name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="reg-email">
            {dict.auth.register.emailLabel}
          </label>
          <input
            id="reg-email"
            type="email"
            className="form-input"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="reg-password">
            {dict.auth.register.passwordLabel}
          </label>
          <input
            id="reg-password"
            type="password"
            className="form-input"
            autoComplete="new-password"
            placeholder={dict.auth.register.passwordPlaceholder}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>

        <div className="checkbox-row">
          <input
            id="reg-terms"
            type="checkbox"
            className="checkbox-input"
            checked={acceptedTerms}
            onChange={(e) => setAcceptedTerms(e.target.checked)}
            required
          />
          <label htmlFor="reg-terms">
            {dict.auth.register.acceptPrefix}
            <button
              type="button"
              className="inline-link"
              onClick={() => onNavigate('cgu')}
            >
              {dict.auth.register.termsLink}
            </button>
            {dict.auth.register.andText}
            <button
              type="button"
              className="inline-link"
              onClick={() => onNavigate('confidentialite')}
            >
              {dict.auth.register.privacyLink}
            </button>
            {dict.auth.register.dotSuffix}
          </label>
        </div>

        <button
          type="submit"
          className="primary-btn"
          style={{ width: '100%' }}
          disabled={busy}
        >
          {busy ? dict.auth.register.submittingBtn : dict.auth.register.submitBtn}
        </button>
      </form>

      <p className="form-hint" style={{ marginTop: 18 }}>
        {dict.auth.register.alreadyAccount}
        <button
          type="button"
          className="inline-link"
          onClick={() => onNavigate('login')}
        >
          {dict.auth.register.signInBtn}
        </button>
      </p>
    </AuthPageShell>
  );
}
