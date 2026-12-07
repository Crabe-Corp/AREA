import { StatusBadge } from '../../components/ui/StatusBadge';
import type { AccessibilityPrefs, FontScale, ThemeMode } from '../../types/api';

interface AccessibilityViewProps {
  theme: ThemeMode;
  a11y: AccessibilityPrefs;
  onToggleTheme: () => void;
  onUpdateA11y: (patch: Partial<AccessibilityPrefs>) => void;
}

const AREA_CONTRASTS = [
  {
    role: 'Primaire / Primary',
    light: '#234B89',
    dark: '#A8C8FF',
    ratio: '8.02:1 / 8.87:1',
    criterion: 'AAA (1.4.6)',
  },
  {
    role: 'Texte principal / On surface',
    light: '#172338',
    dark: '#EDF3FC',
    ratio: '14.66:1 / 13.51:1',
    criterion: 'AAA (1.4.6)',
  },
  {
    role: 'Texte secondaire / Secondary',
    light: '#4C5B70',
    dark: '#B8C7D9',
    ratio: '6.44:1 / 8.81:1',
    criterion: 'AA+ (1.4.3)',
  },
  {
    role: 'Succès instrumental (sans vert standard)',
    light: '#205C78',
    dark: '#83CAE3',
    ratio: '6.83:1 / 8.27:1',
    criterion: 'AA+ (1.4.1 & 1.4.3)',
  },
  {
    role: 'Erreur & notification (sans rouge standard)',
    light: '#773D82',
    dark: '#E0ADEB',
    ratio: '7.05:1 / 8.14:1',
    criterion: 'AAA (1.4.1 & 1.4.6)',
  },
  {
    role: 'En cours / Running',
    light: '#795200',
    dark: '#F2CE84',
    ratio: '6.48:1 / 10.00:1',
    criterion: 'AA+ (1.4.3)',
  },
  {
    role: 'Contour instrumental / Outline',
    light: '#6D7B8E',
    dark: '#8798B0',
    ratio: '4.01:1 / 5.13:1',
    criterion: 'AA Non-texte ≥ 3:1 (1.4.11)',
  },
];

const FONT_SCALES: { value: FontScale; label: string }[] = [
  { value: '100', label: 'Taille 100 %' },
  { value: '115', label: 'Taille 115 %' },
  { value: '130', label: 'Taille 130 %' },
];

export function AccessibilityView({
  theme,
  a11y,
  onToggleTheme,
  onUpdateA11y,
}: AccessibilityViewProps) {
  return (
    <div className="page-stack">
      <section className="outlined-card" aria-labelledby="a11y-controls-title">
        <div className="section-header-row">
          <div>
            <span className="builder-step-tag">Personnalisation immédiate · WCAG 2.1 AA</span>
            <h2 id="a11y-controls-title" className="section-title">
              Adapter l&apos;affichage à ton confort
            </h2>
          </div>
          <StatusBadge status="success" />
        </div>

        <p className="routine-trigger">
          Ces préférences s&apos;appliquent instantanément sur l&apos;ensemble des pages (y compris
          Connexion et Inscription) et sont mémorisées localement dans ton navigateur.
        </p>

        <div className="toolbar-row" style={{ marginTop: 16, marginBottom: 16 }}>
          <div className="filter-pills" role="group" aria-label="Échelle du texte">
            {FONT_SCALES.map((item) => (
              <button
                key={item.value}
                type="button"
                className={`filter-pill ${a11y.fontScale === item.value ? 'is-active' : ''}`}
                aria-pressed={a11y.fontScale === item.value}
                onClick={() => onUpdateA11y({ fontScale: item.value })}
              >
                {item.label}
              </button>
            ))}
          </div>

          <button type="button" className="secondary-btn" onClick={onToggleTheme}>
            Basculer en mode {theme === 'light' ? 'Sombre (#101824)' : 'Clair (#F4F7FC)'}
          </button>
        </div>

        <div className="setting-toggle-row">
          <div>
            <h3 className="routine-title">Mouvement réduit (zéro parallaxe ni transition)</h3>
            <p className="form-hint">
              Complète automatiquement la préférence système <code>prefers-reduced-motion</code>.
            </p>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={a11y.reducedMotion}
            aria-label="Activer le mode mouvement réduit"
            className={`switch-btn ${a11y.reducedMotion ? 'is-on' : ''}`}
            onClick={() => onUpdateA11y({ reducedMotion: !a11y.reducedMotion })}
          >
            <span className="switch-track">
              <span className="switch-thumb" />
            </span>
          </button>
        </div>

        <div className="setting-toggle-row">
          <div>
            <h3 className="routine-title">Contours haute visibilité (2 px)</h3>
            <p className="form-hint">
              Renforce l&apos;épaisseur des bordures sur les cartes, formulaires et contrôles.
            </p>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={a11y.highContrastBorders}
            aria-label="Activer les contours haute visibilité"
            className={`switch-btn ${a11y.highContrastBorders ? 'is-on' : ''}`}
            onClick={() =>
              onUpdateA11y({ highContrastBorders: !a11y.highContrastBorders })
            }
          >
            <span className="switch-track">
              <span className="switch-thumb" />
            </span>
          </button>
        </div>
      </section>

      <article className="legal-article" aria-labelledby="a11y-statement-title">
        <span className="builder-step-tag">Déclaration de conformité · FIN-05</span>
        <h2 id="a11y-statement-title">
          Engagement d&apos;accessibilité — Charte AREA (Niveau WCAG 2.1 AA)
        </h2>
        <p>
          L&apos;équipe <strong>Solar</strong> conçoit le client Web et l&apos;application mobile
          Android selon la direction artistique <strong>AREA</strong> afin de garantir un accès
          équitable aux personnes utilisant un lecteur d&apos;écran, la navigation exclusivement au
          clavier, un zoom typographique jusqu&apos;à 200 % ou présentant une déficience de
          perception des couleurs.
        </p>

        <h3>1. Indépendance chromatique et daltonisme (Critère 1.4.1)</h3>
        <ul>
          <li>
            La palette AREA proscrit volontairement le couple rouge/vert standard au profit de
            teintes distinctes en luminance et en teinte : bleu pétrole (<code>#205C78</code>) pour
            les succès, prune (<code>#773D82</code>) pour les erreurs et ocre (<code>#795200</code>)
            pour les exécutions en cours.
          </li>
          <li>
            Aucun état n&apos;est transmis par la couleur seule : chaque badge associe
            systématiquement un pictogramme vectoriel dédié (<code>✓</code>, <code>!</code>,{' '}
            <code>◷</code>) et un libellé explicite.
          </li>
        </ul>

        <h3>2. Ratios de contraste mesurés (Critères 1.4.3 & 1.4.11)</h3>
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Rôle sémantique</th>
                <th scope="col">Thème Clair</th>
                <th scope="col">Thème Sombre</th>
                <th scope="col">Contraste L / D</th>
                <th scope="col">Conformité</th>
              </tr>
            </thead>
            <tbody>
              {AREA_CONTRASTS.map((row) => (
                <tr key={row.role}>
                  <td>
                    <strong>{row.role}</strong>
                  </td>
                  <td>
                    <span className="swatch-dot" style={{ backgroundColor: row.light }} />
                    <code>{row.light}</code>
                  </td>
                  <td>
                    <span className="swatch-dot" style={{ backgroundColor: row.dark }} />
                    <code>{row.dark}</code>
                  </td>
                  <td>{row.ratio}</td>
                  <td>{row.criterion}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <h3>3. Navigation clavier, cibles tactiles et sémantique ARIA (Critères 2.1.1, 2.4.7, 2.5.5, 4.1.2)</h3>
        <ul>
          <li>
            <strong>Lien d&apos;évitement :</strong> présent en tête de chaque page (
            <em>« Aller au contenu principal »</em>) et visible dès la première tabulation.
          </li>
          <li>
            <strong>Anneau de focus visible :</strong> contour net <code>2 px</code> sur tous les
            contrôles interactifs, y compris dans les fenêtres modales.
          </li>
          <li>
            <strong>Cibles dimensionnées :</strong> boutons, champs et onglets respectent une
            hauteur minimale de <code>48 × 48 px</code> ; les interrupteurs <code>role=&quot;switch&quot;</code>{' '}
            offrent une zone interactive de <code>64 × 48 px</code>.
          </li>
          <li>
            <strong>Fermeture clavier :</strong> la touche <code>Échap</code> referme le centre de
            notifications ainsi que le constructeur de routines.
          </li>
          <li>
            <strong>Formulaires accessibles :</strong> chaque champ possède un{' '}
            <code>&lt;label htmlFor&gt;</code> explicite, des attributs <code>autoComplete</code>{' '}
            compatibles avec les gestionnaires de mots de passe et un résumé d&apos;erreur focalisé (
            <code>role=&quot;alert&quot;</code>) en cas de saisie invalide.
          </li>
        </ul>

        <h3>4. Périmètre audité & Signalement</h3>
        <p>
          Écrans couverts : Connexion (<code>/login</code>), Inscription (<code>/register</code>),
          Accueil (<code>/</code>), Mes routines (<code>/routines</code>), Constructeur Solar,
          Explorer (<code>/explorer</code>), Services OAuth2 (<code>/services</code>) et Paramètres
          RGPD (<code>/settings</code>). Pour signaler tout obstacle d&apos;accessibilité :{' '}
          <code>accessibility@solar.epitech.eu</code>.
        </p>
      </article>
    </div>
  );
}
