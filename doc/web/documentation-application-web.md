# Documentation Technique - Client Web AREA (Solar · React)

> **État actuel** : application Web SPA fonctionnelle (`http://localhost:3000` en dev et via Docker/Nginx), connectée en temps réel aux endpoints FastAPI (Auth, Services OAuth2 / Clés API, Workflows, Hooks, Logs), avec fallback automatique sur base locale simulée (`mockDatabase.ts`) lorsque le backend ou un endpoint est indisponible.

---

## 1. Vue d'ensemble & Architecture

Le client Web est développé en **React 19 + TypeScript + Vite 8** sous `frontend/src/web/src/` et suit une architecture modulaire en 4 couches :

1. **Présentation (`features/`, `components/ui/`, `styles/`)** :
   - Vues métier découpées par domaine (`auth/`, `dashboard/`, `builder/`, `routines/`, `explorer/`, `services/`, `settings/`, `legal/`, `help/`).
   - Composants transverses (`AppFooter.tsx`, `StatusBadge.tsx`, `Icons.tsx`, fond animé WebGL `SunBackground.tsx` + `SunControls.tsx`).
   - Design system CSS basé sur `styles/tokens.css` (variables sémantiques Clair/Sombre) et `styles/area.css`.
2. **Navigation & Internationalisation (`lib/router.ts`, `i18n/`)** :
   - Routeur SPA léger (`useSpaRouter`, History API) synchronisé avec les titres de page localisés.
   - Dictionnaires JSON strictement typés **FR / EN** (`i18n/locales/fr.json`, `i18n/locales/en.json`), sans aucun texte d'interface codé en dur.
3. **État applicatif (`App.tsx`)** :
   - Orchestration centrale de la session utilisateur, du catalogue de services découvert, des routines, des journaux d'exécution, des préférences d'accessibilité (`solar_a11y_prefs`), du thème (`solar_theme`) et de la configuration du soleil 3D (`solar_sun_config`).
   - Chargement paresseux (`React.lazy` + `Suspense`) de chaque vue pour limiter le bundle initial.
4. **Données & Réseau (`lib/api/client.ts`, `types/api.ts`, `data/seedData.ts`, `data/mockDatabase.ts`)** :
   - Client HTTP typé sur le contrat OpenAPI v3 avec injection automatique du Bearer JWT, rafraîchissement transparent sur `401` (`POST /api/v1/auth/refresh`), gestion du rate-limit `429 Retry-After` et consommation des callbacks OAuth2 (`consumeOAuthCallbackFromUrl`).

Documents et schémas associés :
- Choix technique : [choix-technique-react.md](choix-technique-react.md) · [PoC Web (`Technical_choice.md`)](../../poc/web/Technical_choice.md)
- Charte graphique & Identité : [charte-identite-solar-web.md](brand/charte-identite-solar-web.md)
- Schémas Draw.io : [Architecture Web](schemas/web-architecture.drawio) · [Parcours utilisateur](schemas/web-navigation-flow.drawio)

```mermaid
flowchart TB
  UI["1. Présentation (features/, components/ui/, styles/, i18n/)"] --> State["2. État & Routage (App.tsx, lib/router.ts)"]
  State --> Client["3. Client HTTP & Fallback (client.ts, types/api.ts, mockDatabase.ts)"]
  Client --> API["Backend FastAPI (/about.json, /api/v1/auth, /services, /workflows)"]
```

```mermaid
flowchart LR
  Login["/login · /register"] --> Home["/ Accueil (Soleil 3D)"]
  Home --> Services["/services (OAuth2 & Clés API)"]
  Home --> Studio["/builder (Trigger → IF/ELSE → REActions)"]
  Home --> Routines["/routines (Journaux, Dry-run, Hook)"]
  Home --> Explorer["/explorer (Modèles)"]
  Home --> Settings["/settings · /accessibilite · /cgu · /aide"]
```

### Mode Réel vs Fallback hors-ligne
- **Mode Réel (`live-db` / `live-seed`)** : dès que le backend répond sur `/health`, `/about.json` et `/api/v1/...`, le client utilise les données PostgreSQL réelles et expose dans le Studio uniquement les services découverts sur `/about.json` (actuellement `github` et `discord`).
- **Fallback local (`offline` / `501`)** : si le backend est injoignable (erreur réseau) ou qu'un endpoint renvoie `501 Not Implemented` / `404`, `shouldFallbackToMockDb()` bascule de manière transparente sur `mockDatabase.ts` (persisté en `localStorage`) afin de garder l'interface testable hors-ligne. Les erreurs métier ou de configuration (`400`, `401`, `422`, `503`) remontent directement à l'utilisateur.

---

## 2. Parcours, Routes & Écrans implémentés

| Route | Fichier | Rôle |
|---|---|---|
| `/login`, `/verify-email` | `features/auth/LoginPage.tsx` | Connexion e-mail/mot de passe, gestion `429 Retry-After`, validation d'e-mail via token (`?token=`), boutons OIDC Google / GitHub. |
| `/register` | `features/auth/RegisterPage.tsx` | Création de compte, acceptation CGU/RGPD, renvoi d'e-mail de vérification (`resend-verification`), boutons OIDC. |
| `/` (`/accueil`) | `features/dashboard/HomeView.tsx` | Accueil minimaliste avec fond Soleil 3D interactif, accès rapide au Studio et suivi des routines actives / dernières exécutions. |
| `/builder` (`/studio`) | `features/builder/WorkflowStudioView.tsx`, `FlowNodes.tsx` | Studio visuel React Flow (`@xyflow/react`) : Trigger, Condition IF/ELSE, REActions multi-étapes, interpolation `{{ trigger.* }}`, test `dry-run` et sauvegarde. |
| `/routines` | `features/routines/RoutinesView.tsx` | Liste et filtres (Toutes / Actives / En pause), activation/pause, suppression confirmée en 2 étapes, panneau **Activité** (Journaux, Exécuter, Dry-run, Diagnostic) et onglet **Hook** (`poll` / `webhook`, sondage manuel, rotation secret HMAC). |
| `/explorer` | `features/explorer/ExplorerView.tsx` | Catalogue de modèles prêts à l'emploi adoptables en un clic. |
| `/services` | `features/services/ServicesView.tsx`, `OAuthConfigForm.tsx`, `ApiKeyConfigForm.tsx` | État des intégrations (`GET /api/v1/services`), flux OAuth2 (`Connecter` / `Déconnecter`), configuration dynamique de providers OAuth2 (`PUT /oauth-config` + ajout de services personnalisés), et saisie de clés API/bot (ex. Discord Webhook URL / Bot Token). |
| `/settings` (`/parametres`) | `features/settings/SettingsView.tsx` | Profil utilisateur (`/auth/me`), préférences d'affichage, état de synchronisation serveur et outils RGPD (export / réinitialisation). |
| `/accessibilite` | `features/legal/AccessibilityView.tsx` | Réglages WCAG 2.1 AA persistés : taille du texte (`100 %`, `115 %`, `130 %`), contraste renforcé, réduction des animations, mode simplifié et déclaration de conformité. |
| `/cgu`, `/confidentialite` | `features/legal/LegalView.tsx` | Mentions légales, Conditions Générales d'Utilisation et registre des traitements RGPD. |
| `/aide` | `features/help/HelpView.tsx` | Diagnostic serveur (`/health`, `/about.json`), latence et variables disponibles. |

---

## 3. Workflow Builder Visuel (MVP-18)

Le Studio (`/builder`) repose sur **`@xyflow/react` v13** et permet de construire des automatisations complètes entre **GitHub** et **Discord** (ainsi que tout futur service exposé par `/about.json`) :

- **Nœud Trigger (1 par AREA)** : sélection du service et de l'action (`github.pull_request_opened`, `github.issue_created`, `discord.new_message`), configuration cible (`owner/repo` ou `channel_id`).
- **Nœud Condition IF / ELSE (optionnel)** : sélection dynamique d'un champ issu du déclencheur (`trigger.branch`, `trigger.repo`, `trigger.title`, `trigger.content`, etc.), opérateur (`eq`, `neq`, `contains`, `not_contains`, `gt`, `lt`, `exists`, `is_empty`) et deux sorties distinctes **THEN** (`ALORS`) et **ELSE** (`SINON`).
- **Nœuds REActions (chaînage linéaire ou par branche)** :
  - `github.create_issue` (`owner/repo`, titre).
  - `github.comment_pr_or_issue` (`owner/repo#numero`, commentaire).
  - `discord.send_message` (`channel_id` ou `https://discord.com/api/webhooks/...`, contenu).
- **Variables dynamiques `{{ key }}`** : pastilles cliquables dans le tiroir de configuration insérant les clés de sortie du Trigger (`{{ trigger.title }}`, `{{ trigger.author }}`, `{{ trigger.url }}`, etc.).
- **Validation & Test** : bouton **Tester** (`POST /api/v1/workflows/preflight` + `dry-run` local/serveur) et bouton **Enregistrer / Mettre à jour** (`POST /api/v1/workflows` ou `PATCH /api/v1/workflows/{id}`).

---

## 4. Intégration Backend (Contrat OpenAPI v3)

### Endpoints branchés et opérationnels
- **Discovery & Santé** : `GET /health`, `GET /about.json` (services, actions, réactions).
- **Authentification** : `POST /api/v1/auth/register`, `POST /api/v1/auth/verify`, `POST /api/v1/auth/resend-verification`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`.
- **OIDC Google (MVP-08)** : `GET /api/v1/auth/oidc/google/authorize`, `GET /api/v1/auth/oidc/google` *(nécessite `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` et `GOOGLE_REDIRECT_URI=http://localhost:3000/login` dans `.env`)*.
- **Services & OAuth2 (MVP-09)** :
  - `GET /api/v1/services`, `GET /api/v1/services/{service}/authorize`, `GET /api/v1/services/{service}/callback`, `DELETE /api/v1/services/{service}`.
  - `GET /api/v1/services/{service}/oauth-config`, `PUT /api/v1/services/{service}/oauth-config`.
  - `POST /api/v1/services/{service}/credentials` (clés API / Bot Token / Webhook URL).
- **Workflows & Hooks (MVP-10 / MVP-11)** : `GET/POST /api/v1/workflows`, `PATCH/DELETE /api/v1/workflows/{id}`, `POST /api/v1/workflows/{id}/toggle`, `POST /api/v1/workflows/{id}/dry-run`, `POST /api/v1/workflows/{id}/execute`, `POST /api/v1/workflows/preflight`, `POST /api/v1/workflows/{id}/preflight`, `GET /api/v1/workflows/{id}/logs`, `GET/PATCH /api/v1/workflows/{id}/hook`, `POST /api/v1/workflows/{id}/hook/poll-now`, `POST /api/v1/workflows/{id}/hook/rotate-secret`.

### Endpoint en attente côté backend
- `GET /api/v1/auth/oidc/github/authorize` & `GET /api/v1/auth/oidc/github` : prêts côté client, renvoient `501 Not Implemented` côté backend (`backend/src/routes/auth.py`).

---

## 5. Identité Visuelle, Accessibilité & i18n

Voir la charte complète dans [charte-identite-solar-web.md](brand/charte-identite-solar-web.md).

- **Identité Solar & Fond 3D** : thème sombre par défaut avec bascule Clair/Sombre (`tokens.css`) et soleil 3D WebGL interactif sur la page d'accueil (`Three.js` dans `SunBackground.tsx` + panneau `SunControls.tsx` avec presets, vitesse de rotation et intensité).
- **Accessibilité WCAG 2.1 AA** :
  - Lien d'évitement `.skip-link`, hiérarchie `<h1>` présente sur toutes les vues (`.sr-only` dans le Studio), région `aria-live="polite"` dans `App.tsx` pour les actions sur les routines.
  - Navigation clavier complète (`Escape` pour fermer popovers/tiroirs, `ArrowUp`/`ArrowDown`/`Home`/`End` dans le menu du Studio, `ArrowLeft`/`ArrowRight` sur les onglets ARIA de `LegalView` et `RoutinesView`).
  - Cibles tactiles `>= 44px`, confirmation en 2 étapes avant suppression d'une routine, palette de statuts adaptée aux daltoniens (`StatusBadge.tsx` : icône + texte + contraste AA), et mise à l'échelle par `font-size` racine (`115 %` / `130 %`) sans casser les coordonnées React Flow.
- **Internationalisation (i18n)** : bascule instantanée **FR ↔ EN** persistée (`LanguageSwitchButton`), pilotée à 100 % par `fr.json` et `en.json`.

---

## 6. Build, Docker & Tests

- **Runtime & Conteneur** (`frontend/src/web/Dockerfile` & `nginx.conf`) :
  - Stage build : `node:22.13.0-alpine3.21` (`npm ci && npm run build`).
  - Stage production : `nginx:1.27.3-alpine` servant le build SPA sur le port `80` (mappé sur `http://localhost:3000` via `docker-compose.yml`).
- **Commandes de vérification locale** :
  ```bash
  cd frontend/src/web
  npm run typecheck   # tsc --noEmit
  npm run lint        # eslint . --max-warnings 0
  npm run test        # vitest run
  npm run build       # tsc -b && vite build
  ```
- **Suite de tests (`12/12` tests Vitest)** :
  - `src/lib/api/client.test.ts` (`7` tests) : contrats HTTP, gestion des headers JWT, erreurs API et fallbacks.
  - `src/lib/crabeapi/crabeApiClient.test.ts` (`5` tests) : client CrabeAPI et passerelle d'état.
