import { useRef, useState, type FormEvent } from 'react';
import { AppFooter } from '../../components/ui/AppFooter';
import { OrbitBrandMark, ThemeIcon } from '../../components/ui/Icons';
import { DEFAULT_USER } from '../../data/seedData';
import { registerUser, setStoredToken, setStoredUser } from '../../lib/api/client';
import type { AppRoute, ThemeMode, UserProfileResponse } from '../../types/api';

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
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const errorRef = useRef<HTMLDivElement>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (name.trim().length < 2 || !email.trim().includes('@')) {
      setError('Renseigne ton prénom et une adresse e-mail valide.');
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }
    if (password.length < 8) {
      setError('Le mot de passe doit contenir au moins 8 caractères.');
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }
    if (!acceptedTerms) {
      setError('Accepte les CGU pour continuer.');
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }

    setBusy(true);
    try {
      const result = await registerUser({
        name: name.trim(),
        email: email.trim(),
        password,
        locale: 'fr',
      });
      onAuthenticated(result.user, `Compte créé pour ${result.user.name}`);
      onNavigate('accueil');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Inscription impossible.');
      requestAnimationFrame(() => errorRef.current?.focus());
    } finally {
      setBusy(false);
    }
  }

  function handleOidc(provider: 'github' | 'google') {
    const ssoUser: UserProfileResponse = {
      ...DEFAULT_USER,
      id: crypto.randomUUID(),
      name: provider === 'github' ? 'Membre GitHub' : 'Membre Google',
    };
    setStoredToken(`oidc-${provider}-token`);
    setStoredUser(ssoUser);
    onAuthenticated(ssoUser, `Inscrit via ${provider}`);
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
        <section className="auth-card" aria-labelledby="register-heading">
          <h1 id="register-heading" className="section-title" style={{ fontSize: 22, marginBottom: 4 }}>
            Créer un compte
          </h1>
          <p className="form-hint" style={{ marginBottom: 20 }}>
            Démarre ton espace Solar en quelques secondes.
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
              <label className="form-label" htmlFor="reg-name">
                Prénom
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
                E-mail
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
                Mot de passe
              </label>
              <input
                id="reg-password"
                type="password"
                className="form-input"
                autoComplete="new-password"
                placeholder="8 caractères min."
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
                J&apos;accepte les{' '}
                <button
                  type="button"
                  className="inline-link"
                  onClick={() => onNavigate('cgu')}
                >
                  CGU
                </button>{' '}
                et la{' '}
                <button
                  type="button"
                  className="inline-link"
                  onClick={() => onNavigate('confidentialite')}
                >
                  Politique RGPD
                </button>
                .
              </label>
            </div>

            <button
              type="submit"
              className="primary-btn"
              style={{ width: '100%' }}
              disabled={busy}
            >
              {busy ? 'Création...' : "S'inscrire"}
            </button>
          </form>

          <p className="form-hint" style={{ marginTop: 18 }}>
            Déjà un compte ?{' '}
            <button
              type="button"
              className="inline-link"
              onClick={() => onNavigate('login')}
            >
              Se connecter
            </button>
          </p>
        </section>
      </main>

      <AppFooter
        currentRoute="register"
        isAuthenticated={Boolean(currentUser)}
        onNavigate={onNavigate}
      />
    </div>
  );
}
