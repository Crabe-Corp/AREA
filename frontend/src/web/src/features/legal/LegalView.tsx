import type { AppRoute } from '../../types/api';

interface LegalViewProps {
  section: 'cgu' | 'confidentialite';
  onNavigate: (route: AppRoute) => void;
}

const DATA_INVENTORY = [
  {
    category: 'Identité & Compte',
    fields: 'Nom, adresse e-mail, hachage mot de passe, langue (fr/en)',
    purpose: 'Authentification JWT / OIDC et personnalisation i18n',
    retention: "Jusqu'à suppression du compte (DELETE /me)",
  },
  {
    category: 'Jetons OAuth2 délégués',
    fields: 'Access & refresh tokens chiffrés AES-256-GCM, scopes accordés',
    purpose: 'Exécution autonome des Actions et REActions autorisées',
    retention: 'Révocation immédiate à la déconnexion du service',
  },
  {
    category: 'Définitions de Workflows',
    fields: 'Structure JSONB (Trigger, Condition IF/ELSE, REActions)',
    purpose: 'Orchestration déclarative des automatisations Solar',
    retention: "Jusqu'à suppression de la routine ou du compte",
  },
  {
    category: "Journaux d'exécution",
    fields: 'Statut, durée (ms), horodatage, message diagnostique sans secret',
    purpose: 'Suivi instrumental (« Pendant ce temps... ») et audit',
    retention: 'Rotation glissante de 30 jours',
  },
];

export function LegalView({ section, onNavigate }: LegalViewProps) {
  return (
    <div className="page-stack">
      <div className="toolbar-row" style={{ marginBottom: 0 }}>
        <div className="filter-pills" role="tablist" aria-label="Documents contractuels et RGPD">
          <button
            type="button"
            role="tab"
            aria-selected={section === 'cgu'}
            className={`filter-pill ${section === 'cgu' ? 'is-active' : ''}`}
            onClick={() => onNavigate('cgu')}
          >
            Conditions Générales d&apos;Utilisation & Mentions
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={section === 'confidentialite'}
            className={`filter-pill ${section === 'confidentialite' ? 'is-active' : ''}`}
            onClick={() => onNavigate('confidentialite')}
          >
            Politique de Confidentialité & RGPD
          </button>
        </div>
      </div>

      {section === 'cgu' ? (
        <article className="legal-article" aria-labelledby="cgu-doc-title">
          <span className="builder-step-tag">Cadre contractuel · Dernière mise à jour : Décembre 2026</span>
          <h2 id="cgu-doc-title">Conditions Générales d&apos;Utilisation (CGU) & Mentions Légales</h2>

          <h3>1. Objet de la plateforme Solar</h3>
          <p>
            La plateforme <strong>Solar</strong> (projet Epitech <em>AREA — Action · REAction</em>) fournit un moteur
            d&apos;automatisation permettant aux utilisateurs authentifiés de relier des événements
            issus de services tiers (déclencheurs) à une ou plusieurs actions automatisées
            (réactions), sur interface Web et client mobile Android.
          </p>

          <h3>2. Création de compte et sécurité des accès</h3>
          <ul>
            <li>
              L&apos;accès aux fonctionnalités de création et d&apos;exécution de workflows requiert
              un compte local vérifié (mot de passe d&apos;au moins 8 caractères) ou une connexion
              fédérée OIDC (GitHub, Google).
            </li>
            <li>
              L&apos;utilisateur demeure responsable de la confidentialité de sa session et des
              autorisations OAuth2 qu&apos;il accorde aux connecteurs externes. Chaque connecteur
              peut être révoqué à tout moment depuis l&apos;onglet <strong>Services</strong>.
            </li>
          </ul>

          <h3>3. Usage loyal des automatisations et sécurité réseau (SEC-SSRF)</h3>
          <ul>
            <li>
              Il est strictement interdit de configurer des routines destinées à saturer une API
              tierce, contourner des quotas, provoquer des boucles d&apos;exécution infinies ou
              cibler des adresses réseau privées / internes (loopback, métadonnées cloud).
            </li>
            <li>
              Le moteur Solar applique une interpolation purement déclarative (
              <code>{'{{ trigger.cle }}'}</code>) sans évaluation de code arbitraire et bloque
              automatiquement les requêtes sortantes non conformes.
            </li>
          </ul>

          <h3>4. Propriété intellectuelle & Licences ouvertes</h3>
          <p>
            L&apos;interface graphique <strong>AREA</strong>, son code source React/TypeScript et
            son moteur FastAPI sont réalisés dans le cadre pédagogique <strong>Epitech Tek3</strong>.
            La police typographique <strong>Roboto</strong> est distribuée sous licence libre{' '}
            <strong>Apache 2.0</strong>. Les marques tierces citées (GitHub, Google Workspace,
            Discord, Notion, Jenkins) appartiennent à leurs titulaires respectifs.
          </p>

          <h3>5. Mentions légales</h3>
          <ul>
            <li>
              <strong>Éditeur :</strong> Équipe projet Solar (Crabe-Corp) — Cursus Epitech Technology
              3e année.
            </li>
            <li>
              <strong>Hébergement :</strong> Infrastructure conteneurisée Docker Compose / Nginx
              (déploiement local ou cluster de démonstration).
            </li>
            <li>
              <strong>Contact technique :</strong> <code>contact@solar.epitech.eu</code>
            </li>
          </ul>
        </article>
      ) : (
        <article className="legal-article" aria-labelledby="privacy-doc-title">
          <span className="builder-step-tag">Protection des données · Conformité SEC-GDPR & SEC-CRYPTO</span>
          <h2 id="privacy-doc-title">Politique de Confidentialité & Registre RGPD</h2>
          <p>
            Solar applique le principe de minimisation des données dès la conception (
            <em>Privacy by Design</em>) : seules les informations strictement nécessaires à
            l&apos;authentification et à l&apos;exécution des routines configurées par
            l&apos;utilisateur sont conservées. Aucune donnée n&apos;est vendue, louée ou exploitée
            à des fins publicitaires.
          </p>

          <h3>1. Inventaire des données traitées</h3>
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Catégorie</th>
                  <th scope="col">Données concernées</th>
                  <th scope="col">Finalité</th>
                  <th scope="col">Conservation</th>
                </tr>
              </thead>
              <tbody>
                {DATA_INVENTORY.map((item) => (
                  <tr key={item.category}>
                    <td>
                      <strong>{item.category}</strong>
                    </td>
                    <td>{item.fields}</td>
                    <td>{item.purpose}</td>
                    <td>{item.retention}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h3>2. Chiffrement des jetons et absence de secrets dans les journaux</h3>
          <ul>
            <li>
              Les jetons OAuth2 et clés d&apos;API déléguées sont chiffrés au repos en base
              PostgreSQL à l&apos;aide de l&apos;algorithme authentifié <strong>AES-256-GCM</strong>.
            </li>
            <li>
              Les exports portables de modèles (<code>ENG-TEMPLATES</code>) et les journaux
              d&apos;exécution excluent systématiquement tout jeton brut ou en-tête{' '}
              <code>Authorization</code>.
            </li>
          </ul>

          <h3>3. Exercer tes droits RGPD immédiatement</h3>
          <p>
            Tu disposes d&apos;un droit d&apos;accès, de rectification, de portabilité (Art. 20) et
            d&apos;effacement intégral (Art. 17 — <code>DELETE /api/v1/auth/me</code>) directement
            accessible en libre-service :
          </p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginTop: 8 }}>
            <button
              type="button"
              className="primary-btn"
              onClick={() => onNavigate('settings')}
            >
              Ouvrir mes outils RGPD & Export JSON
            </button>
          </div>
        </article>
      )}
    </div>
  );
}
