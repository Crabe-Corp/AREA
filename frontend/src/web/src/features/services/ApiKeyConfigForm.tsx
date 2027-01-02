import { useState, type FormEvent } from 'react';
import { saveServiceCredentials } from '../../lib/api/client';

interface ApiKeyConfigFormProps {
  service: string;
  displayName: string;
  onClose: () => void;
  onConnected: (service: string) => void;
}

export function ApiKeyConfigForm({
  service,
  displayName,
  onClose,
  onConnected,
}: ApiKeyConfigFormProps) {
  const isDiscord = service === 'discord';
  const isAI = service === 'ai';
  const isDatabase = service === 'database';
  const isJenkins = service === 'jenkins';
  const [webhookUrl, setWebhookUrl] = useState('');
  const [botToken, setBotToken] = useState('');
  const [aiProvider, setAiProvider] = useState('gemini');
  const [aiModel, setAiModel] = useState('');
  const [dbUrl, setDbUrl] = useState('');
  const [dbSslMode, setDbSslMode] = useState('require');
  const [username, setUsername] = useState('');
  const [apiToken, setApiToken] = useState('');
  const [baseUrl, setBaseUrl] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    const credentials: Record<string, string> = {};
    if (isDiscord) {
      if (webhookUrl.trim()) credentials.webhook_url = webhookUrl.trim();
      if (botToken.trim()) credentials.bot_token = botToken.trim();
    } else if (isAI) {
      if (!apiToken.trim()) {
        setError('Renseigne ta clé API LLM personnelle (stockée chiffrée AES-256-GCM).');
        return;
      }
      credentials.provider = aiProvider;
      credentials.api_key = apiToken.trim();
      if (aiModel.trim()) credentials.model = aiModel.trim();
      if (baseUrl.trim()) credentials.base_url = baseUrl.trim();
    } else if (isDatabase) {
      if (!dbUrl.trim()) {
        setError('Renseigne une URL PostgreSQL externe (postgresql://...).');
        return;
      }
      credentials.connection_url = dbUrl.trim();
      if (dbSslMode.trim()) credentials.sslmode = dbSslMode.trim();
    } else if (isJenkins) {
      if (!baseUrl.trim() || !username.trim() || !apiToken.trim()) {
        setError("Renseigne l'URL de l'instance Jenkins, le nom d'utilisateur et l'API Token.");
        return;
      }
      credentials.base_url = baseUrl.trim();
      credentials.username = username.trim();
      credentials.api_token = apiToken.trim();
    } else {
      if (apiToken.trim()) credentials.api_token = apiToken.trim();
      if (baseUrl.trim()) credentials.base_url = baseUrl.trim();
    }

    if (Object.keys(credentials).length === 0) {
      setError(
        isDiscord
          ? 'Renseigne au moins une Webhook URL Discord ou un Bot Token.'
          : 'Renseigne au moins un identifiant API.',
      );
      return;
    }

    setSaving(true);
    try {
      await saveServiceCredentials(service, credentials);
      setSuccess(`Identifiants ${displayName} chiffrés et enregistrés.`);
      onConnected(service);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Échec de l'enregistrement des identifiants.",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <section
      className="panel-card"
      aria-label={`Configurer ${displayName}`}
      style={{ marginBottom: 24 }}
    >
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 12,
          marginBottom: 16,
        }}
      >
        <div>
          <h3 className="routine-title">Connecter {displayName} (Clés API)</h3>
          <p className="routine-trigger" style={{ marginTop: 4 }}>
            {isDiscord
              ? 'Pour envoyer un message sur un salon, une Webhook URL Discord suffit. Ajoute un Bot Token si tu utilises un trigger (polling de messages).'
              : 'Tes identifiants sont chiffrés en AES-256-GCM en base et ne sont jamais renvoyés en clair.'}
          </p>
        </div>
        <button type="button" className="ghost-btn" onClick={onClose}>
          Fermer
        </button>
      </div>

      <form onSubmit={handleSubmit}>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
            gap: 14,
          }}
        >
          {isDiscord ? (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="discord-webhook-url">
                  Webhook URL Discord
                </label>
                <input
                  id="discord-webhook-url"
                  type="url"
                  className="form-input"
                  placeholder="https://discord.com/api/webhooks/..."
                  value={webhookUrl}
                  onChange={(e) => setWebhookUrl(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="discord-bot-token">
                  Bot Token Discord
                </label>
                <input
                  id="discord-bot-token"
                  type="password"
                  className="form-input"
                  placeholder="MTIzNDU2Nzg5..."
                  value={botToken}
                  onChange={(e) => setBotToken(e.target.value)}
                />
              </div>
            </>
          ) : isAI ? (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="ai-provider">
                  Fournisseur LLM
                </label>
                <select
                  id="ai-provider"
                  className="form-input"
                  value={aiProvider}
                  onChange={(e) => setAiProvider(e.target.value)}
                >
                  <option value="gemini">Google Gemini</option>
                  <option value="anthropic">Claude (Anthropic)</option>
                  <option value="openai">ChatGPT (OpenAI)</option>
                  <option value="openai_compatible">OpenAI-compatible (Groq, Mistral, OpenRouter, Ollama…)</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ai-api-key">
                  Clé API personnelle
                </label>
                <input
                  id="ai-api-key"
                  type="password"
                  className="form-input"
                  placeholder="AIza… / sk-ant-… / sk-…"
                  value={apiToken}
                  onChange={(e) => setApiToken(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ai-model">
                  Modèle par défaut (optionnel)
                </label>
                <input
                  id="ai-model"
                  type="text"
                  className="form-input"
                  placeholder={
                    aiProvider === 'gemini'
                      ? 'gemini-2.5-flash'
                      : aiProvider === 'anthropic'
                        ? 'claude-sonnet-4-5-20250929'
                        : 'gpt-4o-mini'
                  }
                  value={aiModel}
                  onChange={(e) => setAiModel(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ai-base-url">
                  URL de base API (optionnel — OpenAI-compatible)
                </label>
                <input
                  id="ai-base-url"
                  type="url"
                  className="form-input"
                  placeholder="https://api.groq.com/openai/v1"
                  value={baseUrl}
                  onChange={(e) => setBaseUrl(e.target.value)}
                />
              </div>
            </>
          ) : isDatabase ? (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="db-connection-url">
                  URL PostgreSQL externe (lecture seule)
                </label>
                <input
                  id="db-connection-url"
                  type="password"
                  className="form-input"
                  placeholder="postgresql://readonly:pass@db.supabase.co:5432/postgres"
                  value={dbUrl}
                  onChange={(e) => setDbUrl(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="db-sslmode">
                  SSL Mode
                </label>
                <select
                  id="db-sslmode"
                  className="form-input"
                  value={dbSslMode}
                  onChange={(e) => setDbSslMode(e.target.value)}
                >
                  <option value="require">require</option>
                  <option value="prefer">prefer</option>
                  <option value="disable">disable</option>
                </select>
              </div>
            </>
          ) : isJenkins ? (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="jenkins-base-url">
                  URL de l&apos;instance Jenkins
                </label>
                <input
                  id="jenkins-base-url"
                  type="url"
                  className="form-input"
                  placeholder="https://jenkins.example.com"
                  value={baseUrl}
                  onChange={(e) => setBaseUrl(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="jenkins-username">
                  Nom d&apos;utilisateur Jenkins
                </label>
                <input
                  id="jenkins-username"
                  type="text"
                  className="form-input"
                  placeholder="admin"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="jenkins-api-token">
                  API Token Jenkins
                </label>
                <input
                  id="jenkins-api-token"
                  type="password"
                  className="form-input"
                  placeholder="Token généré dans Jenkins → Configure"
                  value={apiToken}
                  onChange={(e) => setApiToken(e.target.value)}
                />
              </div>
            </>
          ) : (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="svc-api-token">
                  API Token / Key
                </label>
                <input
                  id="svc-api-token"
                  type="password"
                  className="form-input"
                  placeholder="Token d'accès"
                  value={apiToken}
                  onChange={(e) => setApiToken(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="svc-base-url">
                  URL de l&apos;instance (optionnel)
                </label>
                <input
                  id="svc-base-url"
                  type="url"
                  className="form-input"
                  placeholder="https://..."
                  value={baseUrl}
                  onChange={(e) => setBaseUrl(e.target.value)}
                />
              </div>
            </>
          )}
        </div>

        {error && (
          <p className="status-badge is-error" style={{ marginTop: 12, display: 'block' }}>
            {error}
          </p>
        )}
        {success && (
          <p className="status-badge is-success" style={{ marginTop: 12, display: 'block' }}>
            {success}
          </p>
        )}

        <div style={{ display: 'flex', gap: 12, marginTop: 16 }}>
          <button type="submit" className="primary-btn" disabled={saving}>
            {saving ? 'Enregistrement…' : `Enregistrer & connecter ${displayName}`}
          </button>
          <button type="button" className="ghost-btn" onClick={onClose}>
            Annuler
          </button>
        </div>
      </form>
    </section>
  );
}
