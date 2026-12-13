# Technical Documentation - AREA Web Client (Solar · React)

> **Current status**: functional SPA web application (`http://localhost:3000` in dev and via Docker/Nginx), connected in real time to the FastAPI backend endpoints (Auth, OAuth2 / API Key Services, Workflows, Hooks, Logs), with automatic fallback to a simulated local database (`mockDatabase.ts`) when the backend or an endpoint is unavailable.

---

## 1. Overview & Architecture

The Web client is built with **React 19 + TypeScript + Vite 8** under `frontend/src/web/src/` and follows a modular 4-layer architecture:

1. **Presentation (`features/`, `components/ui/`, `styles/`)**:
   - Domain-split feature views (`auth/`, `dashboard/`, `builder/`, `routines/`, `explorer/`, `services/`, `settings/`, `legal/`, `help/`).
   - Shared UI components (`AppFooter.tsx`, `StatusBadge.tsx`, `Icons.tsx`, interactive WebGL sun backdrop `SunBackground.tsx` + `SunControls.tsx`).
   - CSS design system based on `styles/tokens.css` (Light/Dark semantic tokens) and `styles/area.css`.
2. **Routing & Internationalization (`lib/router.ts`, `i18n/`)**:
   - Lightweight SPA router (`useSpaRouter`, History API) synchronized with localized page titles.
   - Strictly typed **FR / EN** JSON dictionaries (`i18n/locales/fr.json`, `i18n/locales/en.json`), with zero hardcoded UI text.
3. **Application State (`App.tsx`)**:
   - Central orchestration for user session, discovered service catalog, routines, execution logs, accessibility preferences (`solar_a11y_prefs`), theme (`solar_theme`), and 3D sun configuration (`solar_sun_config`).
   - Route-level lazy loading (`React.lazy` + `Suspense`) to keep the initial bundle small.
4. **Data & Networking (`lib/api/client.ts`, `types/api.ts`, `data/seedData.ts`, `data/mockDatabase.ts`)**:
   - Typed HTTP client aligned with the OpenAPI v3 contract, featuring automatic Bearer JWT injection, transparent `401` token refresh (`POST /api/v1/auth/refresh`), `429 Retry-After` rate-limit handling, and OAuth2 callback consumption (`consumeOAuthCallbackFromUrl`).

Related documents and diagrams:
- Technical choice: [choix-technique-react.md](choix-technique-react.md) · [Web PoC (`Technical_choice.md`)](../../poc/web/Technical_choice.md)
- Brand & Design System: [charte-identite-solar-web.md](brand/charte-identite-solar-web.md)
- Draw.io diagrams: [Web Architecture](schemas/web-architecture.drawio) · [User Navigation Flow](schemas/web-navigation-flow.drawio)

```mermaid
flowchart TB
  UI["1. Presentation (features/, components/ui/, styles/, i18n/)"] --> State["2. State & Routing (App.tsx, lib/router.ts)"]
  State --> Client["3. HTTP Client & Fallback (client.ts, types/api.ts, mockDatabase.ts)"]
  Client --> API["FastAPI Backend (/about.json, /api/v1/auth, /services, /workflows)"]
```

```mermaid
flowchart LR
  Login["/login · /register"] --> Home["/ Home (3D Sun)"]
  Home --> Services["/services (OAuth2 & API Keys)"]
  Home --> Studio["/builder (Trigger → IF/ELSE → REActions)"]
  Home --> Routines["/routines (Logs, Dry-run, Hook)"]
  Home --> Explorer["/explorer (Templates)"]
  Home --> Settings["/settings · /accessibilite · /cgu · /aide"]
```

### Live Mode vs Offline Fallback
- **Live Mode (`live-db` / `live-seed`)**: whenever the backend responds on `/health`, `/about.json`, and `/api/v1/...`, the client uses real PostgreSQL data and exposes in the Studio only the services discovered via `/about.json` (currently `github` and `discord`).
- **Local Fallback (`offline` / `501`)**: if the backend is unreachable (network error) or an endpoint returns `501 Not Implemented` / `404`, `shouldFallbackToMockDb()` transparently falls back to `mockDatabase.ts` (persisted in `localStorage`) so the UI remains testable offline. Business or configuration errors (`400`, `401`, `422`, `503`) are surfaced directly to the user.

---

## 2. User Flows, Routes & Implemented Views

| Route | File | Role |
|---|---|---|
| `/login`, `/verify-email` | `features/auth/LoginPage.tsx` | Email/password sign-in, `429 Retry-After` handling, email verification via token (`?token=`), Google / GitHub OIDC buttons. |
| `/register` | `features/auth/RegisterPage.tsx` | Account creation, Terms/GDPR consent, verification email resend (`resend-verification`), OIDC buttons. |
| `/` (`/accueil`) | `features/dashboard/HomeView.tsx` | Minimalist home screen with interactive 3D Sun backdrop, quick Studio access, and active routines / recent executions summary. |
| `/builder` (`/studio`) | `features/builder/WorkflowStudioView.tsx`, `FlowNodes.tsx` | Visual React Flow studio (`@xyflow/react`): Trigger, IF/ELSE Condition, chained REActions, `{{ trigger.* }}` interpolation, `dry-run` testing, and saving. |
| `/routines` | `features/routines/RoutinesView.tsx` | Routine list & filters (All / Active / Paused), enable/pause toggle, 2-step delete confirmation, **Activity** panel (Logs, Execute, Dry-run, Diagnostics), and **Hook** tab (`poll` / `webhook`, manual poll, HMAC secret rotation). |
| `/explorer` | `features/explorer/ExplorerView.tsx` | Ready-to-use workflow templates adoptable in one click. |
| `/services` | `features/services/ServicesView.tsx`, `OAuthConfigForm.tsx`, `ApiKeyConfigForm.tsx` | Integration status (`GET /api/v1/services`), OAuth2 connect/disconnect flow, dynamic OAuth2 provider configuration (`PUT /oauth-config` + custom services), and API key / bot credentials input (e.g. Discord Webhook URL / Bot Token). |
| `/settings` (`/parametres`) | `features/settings/SettingsView.tsx` | User profile (`/auth/me`), display preferences, server sync status, and GDPR tools (export / reset). |
| `/accessibilite` | `features/legal/AccessibilityView.tsx` | Persisted WCAG 2.1 AA preferences: text scale (`100%`, `115%`, `130%`), reinforced contrast, reduced motion, simplified mode, and accessibility statement. |
| `/cgu`, `/confidentialite` | `features/legal/LegalView.tsx` | Legal notice, Terms of Service, and GDPR data processing register. |
| `/aide` | `features/help/HelpView.tsx` | Server diagnostics (`/health`, `/about.json`), latency, and available variables. |

---

## 3. Visual Workflow Builder (MVP-18)

The Studio (`/builder`) is powered by **`@xyflow/react` v13** and lets users build end-to-end automations between **GitHub** and **Discord** (as well as any future service exposed by `/about.json`):

- **Trigger Node (1 per AREA)**: service and action selector (`github.pull_request_opened`, `github.issue_created`, `discord.new_message`) with target configuration (`owner/repo` or `channel_id`).
- **IF / ELSE Condition Node (optional)**: dynamic field selector derived from the trigger outputs (`trigger.branch`, `trigger.repo`, `trigger.title`, `trigger.content`, etc.), operator (`eq`, `neq`, `contains`, `not_contains`, `gt`, `lt`, `exists`, `is_empty`), and two distinct outputs: **THEN** and **ELSE**.
- **REAction Nodes (linear or branch-based chaining)**:
  - `github.create_issue` (`owner/repo`, title).
  - `github.comment_pr_or_issue` (`owner/repo#number`, comment body).
  - `discord.send_message` (`channel_id` or `https://discord.com/api/webhooks/...`, message content).
- **Dynamic `{{ key }}` Tokens**: clickable chips in the configuration drawer that insert trigger output variables (`{{ trigger.title }}`, `{{ trigger.author }}`, `{{ trigger.url }}`, etc.).
- **Validation & Testing**: **Test** button (`POST /api/v1/workflows/preflight` + `dry-run`) and **Save / Update** button (`POST /api/v1/workflows` or `PATCH /api/v1/workflows/{id}`).

---

## 4. Backend Integration (OpenAPI v3 Contract)

### Connected & Operational Endpoints
- **Discovery & Health**: `GET /health`, `GET /about.json` (services, actions, reactions).
- **Authentication**: `POST /api/v1/auth/register`, `POST /api/v1/auth/verify`, `POST /api/v1/auth/resend-verification`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`.
- **Google OIDC (MVP-08)**: `GET /api/v1/auth/oidc/google/authorize`, `GET /api/v1/auth/oidc/google` *(requires `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GOOGLE_REDIRECT_URI=http://localhost:3000/login` in `.env`)*.
- **Services & OAuth2 (MVP-09)**:
  - `GET /api/v1/services`, `GET /api/v1/services/{service}/authorize`, `GET /api/v1/services/{service}/callback`, `DELETE /api/v1/services/{service}`.
  - `GET /api/v1/services/{service}/oauth-config`, `PUT /api/v1/services/{service}/oauth-config`.
  - `POST /api/v1/services/{service}/credentials` (API keys / Bot Token / Webhook URL).
- **Workflows & Hooks (MVP-10 / MVP-11)**: `GET/POST /api/v1/workflows`, `PATCH/DELETE /api/v1/workflows/{id}`, `POST /api/v1/workflows/{id}/toggle`, `POST /api/v1/workflows/{id}/dry-run`, `POST /api/v1/workflows/{id}/execute`, `POST /api/v1/workflows/preflight`, `POST /api/v1/workflows/{id}/preflight`, `GET /api/v1/workflows/{id}/logs`, `GET/PATCH /api/v1/workflows/{id}/hook`, `POST /api/v1/workflows/{id}/hook/poll-now`, `POST /api/v1/workflows/{id}/hook/rotate-secret`.

### Pending Backend Endpoint
- `GET /api/v1/auth/oidc/github/authorize` & `GET /api/v1/auth/oidc/github`: wired on the client side, currently returning `501 Not Implemented` on the backend (`backend/src/routes/auth.py`).

---

## 5. Visual Identity, Accessibility & i18n

See the full design specification in [charte-identite-solar-web.md](brand/charte-identite-solar-web.md).

- **Solar Identity & 3D Backdrop**: dark theme by default with Light/Dark toggle (`tokens.css`) and interactive WebGL 3D sun on the home page (`Three.js` in `SunBackground.tsx` + `SunControls.tsx` panel with presets, rotation speed, and glow intensity).
- **WCAG 2.1 AA Accessibility**:
  - `.skip-link` skip navigation, `<h1>` heading present on every view (`.sr-only` in Studio), `aria-live="polite"` status region in `App.tsx` for routine actions.
  - Full keyboard navigation (`Escape` closes popovers/drawers, `ArrowUp`/`ArrowDown`/`Home`/`End` in Studio menu, `ArrowLeft`/`ArrowRight` on ARIA `tablist` controls in `LegalView` and `RoutinesView`).
  - Touch targets `>= 44px`, 2-step delete confirmation for routines, colorblind-safe status palette (`StatusBadge.tsx`: icon + text + AA contrast), and root `font-size` text scaling (`115%` / `130%`) without CSS `zoom` breaking React Flow coordinates.
- **Internationalization (i18n)**: instant persisted **FR ↔ EN** switching (`LanguageSwitchButton`), 100% driven by `fr.json` and `en.json`.

---

## 6. Build, Docker & Tests

- **Runtime & Container** (`frontend/src/web/Dockerfile` & `nginx.conf`):
  - Build stage: `node:22.13.0-alpine3.21` (`npm ci && npm run build`).
  - Production stage: `nginx:1.27.3-alpine` serving the SPA bundle on port `80` (mapped to `http://localhost:3000` in `docker-compose.yml`).
- **Local verification commands**:
  ```bash
  cd frontend/src/web
  npm run typecheck   # tsc --noEmit
  npm run lint        # eslint . --max-warnings 0
  npm run test        # vitest run
  npm run build       # tsc -b && vite build
  ```
- **Test suite (`12/12` Vitest tests)**:
  - `src/lib/api/client.test.ts` (`7` tests): HTTP contracts, JWT header injection, API error handling, and fallbacks.
  - `src/lib/crabeapi/crabeApiClient.test.ts` (`5` tests): CrabeAPI client and state bridge.
