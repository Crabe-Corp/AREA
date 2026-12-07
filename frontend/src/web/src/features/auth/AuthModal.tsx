import { useEffect, useRef, useState, type FormEvent } from 'react';
import { loginUser, registerUser, setStoredToken } from '../../lib/api/client';
import type { UserProfileResponse } from '../../types/api';

interface AuthModalProps {
  user: UserProfileResponse | null;
  onAuthenticated: (user: UserProfileResponse | null, note?: string) => void;
  onClose: () => void;
}

export function AuthModal({ user, onAuthenticated, onClose }: AuthModalProps) {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [name, setName] = useState('Alex');
  const [email, setEmail] = useState(user?.email ?? 'alex@area.epitech.eu');
  const [password, setPassword] = useState('');
  const [locale, setLocale] = useState<'fr' | 'en'>('fr');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const errorRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (!email.includes('@')) {
      setError('Saisis une adresse e-mail valide.');
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }
    if (password.length < 8) {
      setError('Le mot de passe doit contenir au moins 8 caractères (contrat MVP-07).');
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }

    setBusy(true);
    try {
      const result =
        mode === 'login'
          ? await loginUser({ email: email.trim(), password })
          : await registerUser({
              name: name.trim() || 'Alex',
              email: email.trim(),
              password,
              locale,
            });

      onAuthenticated(
        result.user,
        result.simulated
          ? `Session ouverte pour ${result.user.name} (contrat /api/v1/auth simulé)`
          : `Connecté en tant que ${result.user.name}`,
      );
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de l'authentification.");
      requestAnimationFrame(() => errorRef.current?.focus());
    } finally {
      setBusy(false);
    }
  }

  function handleOidc(provider: 'google' | 'github') {
    setStoredToken(`oidc-${provider}-session`);
    onAuthenticated(
      {
        id: '00000000-0000-4000-8000-000000000002',
        name: provider === 'github' ? 'Alex (GitHub SSO)' : 'Alex (Google SSO)',
        email: 'alex@area.epitech.eu',
        role: 'user',
        locale: 'fr',
        is_verified: true,
        created_at: new Date().toISOString(),
      },
      `Authentification OIDC ${provider.toUpperCase()} initialisée`,
    );
    onClose();
  }

  function handleLogout() {
    setStoredToken(null);
    onAuthenticated(null, 'Session déconnectée');
    onClose();
  }

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="auth-modal-title"
    >
      <div className="modal-card is-narrow">
        <div className="modal-header">
          <div>
            <span className="builder-step-tag">Espace Compte · MVP-07 / MVP-08</span>
            <h2 id="auth-modal-title" className="modal-title">
              {mode === 'login' ? 'Connexion à area' : 'Créer un compte area'}
            </h2>
          </div>
          <button
            type="button"
            className="icon-btn"
            aria-label="Fermer la fenêtre de compte"
            onClick={onClose}
          >
            Fermer
          </button>
        </div>

        <div className="filter-pills" style={{ marginBottom: 16 }}>
          <button
            type="button"
            className={`filter-pill ${mode === 'login' ? 'is-active' : ''}`}
            onClick={() => setMode('login')}
          >
            Connexion
          </button>
          <button
            type="button"
            className={`filter-pill ${mode === 'register' ? 'is-active' : ''}`}
            onClick={() => setMode('register')}
          >
            Inscription
          </button>
        </div>

        <div className="sso-row">
          <button
            type="button"
            className="secondary-btn"
            onClick={() => handleOidc('github')}
          >
            SSO GitHub
          </button>
          <button
            type="button"
            className="secondary-btn"
            onClick={() => handleOidc('google')}
          >
            SSO Google
          </button>
        </div>

        <div className="divider-label">ou par identifiants locaux</div>

        {error && (
          <div ref={errorRef} tabIndex={-1} role="alert" className="error-summary">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate>
          {mode === 'register' && (
            <div className="form-group">
              <label className="form-label" htmlFor="auth-name">
                Prénom / Nom
              </label>
              <input
                id="auth-name"
                className="form-input"
                autoComplete="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>
          )}

          <div className="form-group">
            <label className="form-label" htmlFor="auth-email">
              Adresse e-mail
            </label>
            <input
              id="auth-email"
              type="email"
              className="form-input"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="auth-password">
              Mot de passe (8 caractères min.)
            </label>
            <input
              id="auth-password"
              type="password"
              className="form-input"
              autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>

          {mode === 'register' && (
            <div className="form-group">
              <label className="form-label" htmlFor="auth-locale">
                Langue préférée (i18n)
              </label>
              <select
                id="auth-locale"
                className="form-select"
                value={locale}
                onChange={(e) => setLocale(e.target.value as 'fr' | 'en')}
              >
                <option value="fr">Français (fr)</option>
                <option value="en">English (en)</option>
              </select>
            </div>
          )}

          <div className="modal-actions">
            {user && (
              <button type="button" className="ghost-btn" onClick={handleLogout}>
                Déconnecter
              </button>
            )}
            <button type="submit" className="primary-btn" disabled={busy}>
              {busy
                ? 'Vérification...'
                : mode === 'login'
                  ? 'Se connecter'
                  : 'Créer le compte'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
