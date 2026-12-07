import { useRef, useState, type FormEvent } from 'react';
import { AppFooter } from '../../components/ui/AppFooter';
import { OrbitBrandMark, ThemeIcon } from '../../components/ui/Icons';
import { DEFAULT_USER } from '../../data/seedData';
import { loginUser, setStoredToken, setStoredUser } from '../../lib/api/client';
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
  const [email, setEmail] = useState(currentUser?.email ?? 'alex@solar.epitech.eu');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const errorRef = useRef<HTMLDivElement>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (!email.trim().includes('@') || password.length < 8) {
      setError('E-mail valide et mot de passe de 8 caractères minimum requis.');
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }

    setBusy(true);
    try {
      const result = await loginUser({ email: email.trim(), password });
      onAuthenticated(result.user, `Session ouverte pour ${result.user.name}`);
      onNavigate('accueil');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Connexion impossible.');
      requestAnimationFrame(() => errorRef.current?.focus());
    } finally {
      setBusy(false);
    }
  }

  function handleOidc(provider: 'github' | 'google') {
    const ssoUser: UserProfileResponse = {
      ...DEFAULT_USER,
      name: provider === 'github' ? 'Alex (GitHub)' : 'Alex (Google)',
    };
    setStoredToken(`oidc-${provider}-token`);
    setStoredUser(ssoUser);
    onAuthenticated(ssoUser, `Connecté via ${provider}`);
    onNavigate('accueil');
  }

  function handleQuickDemo() {
    setStoredToken('demo-jwt-area');
    setStoredUser(DEFAULT_USER);
    onAuthenticated(DEFAULT_USER, 'Session démo Alex active');
    onNavigate('accueil');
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
          <span className="brand-name">Solar</span>
        </a>

        <button
          type="button"
          className="icon-btn"
          onClick={onToggleTheme}
          aria-label={theme === 'light' ? 'Thème sombre' : 'Thème clair'}
        >
          <ThemeIcon dark={theme === 'dark'} />
        </button>
      </header>

      <main className="auth-center">
        <section className="auth-card" aria-labelledby="login-heading">
          <h1 id="login-heading" className="section-title" style={{ fontSize: 22, marginBottom: 4 }}>
            Connexion
          </h1>
          <p className="form-hint" style={{ marginBottom: 20 }}>
            Accède à tes automatisations Solar.
          </p>

          <div className="sso-row">
            <button
              type="button"
              className="ghost-btn"
              onClick={() => handleOidc('github')}
            >
              GitHub
            </button>
            <button
              type="button"
              className="ghost-btn"
              onClick={() => handleOidc('google')}
            >
              Google
            </button>
          </div>

          <div className="divider-label">ou</div>

          {error && (
            <div ref={errorRef} tabIndex={-1} role="alert" className="error-summary">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} noValidate>
            <div className="form-group">
              <label className="form-label" htmlFor="login-email">
                E-mail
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
                Mot de passe
              </label>
              <input
                id="login-password"
                type="password"
                className="form-input"
                autoComplete="current-password"
                placeholder="8 caractères min."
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
              {busy ? 'Connexion...' : 'Se connecter'}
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
              Créer un compte
            </button>

            <button
              type="button"
              className="inline-link"
              onClick={handleQuickDemo}
            >
              Accès démo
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
