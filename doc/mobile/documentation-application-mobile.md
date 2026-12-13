# Technical Documentation — AREA Mobile Client (Flutter)

> **Current state**: functional mobile application on Android emulator and physical devices, connected to operational FastAPI back-end endpoints, with strict separation between **Real Mode** and **Demo Mode** (mocked data).

---

## 1. Overview & Architecture

The application follows a lightweight 3-layer architecture under `mobile/lib/`:

1. **Presentation (`screens/`, `widgets/`, `theme/`, `l10n/`)**: Material 3 screens, 5-tab floating navigation bar (`MainShell`), dynamic `SolarTheme` (8 planets × Light/Dark), `AppStrings` translations (FR/EN).
2. **Application State (`app.dart`)**: `AreaAppState` (`ChangeNotifier`) exposed via `AreaAppScope` (`InheritedNotifier`).
3. **Data & Networking (`models/api_models.dart`, `services/area_api_client.dart`)**: typed HTTP client aligned with the OpenAPI v3 contract, with automatic JWT refresh on `401`.

Related diagrams:
- [Application architecture (draw.io)](schemas/mobile-architecture.drawio) · [PNG preview](schemas/mobile-architecture.drawio.png)
- [User journey & navigation (draw.io)](schemas/mobile-navigation-flow.drawio) · [PNG preview](schemas/mobile-navigation-flow.drawio.png)

![Flutter Mobile Architecture](schemas/mobile-architecture.drawio.png)

![Mobile User Journey](schemas/mobile-navigation-flow.drawio.png)

### Strict Real Mode vs Demo Mode Separation
- **Default (`isDemoMode = false`)**: the app displays **zero mocked data**. If a back-end endpoint returns `501 Not Implemented`, the corresponding screen explicitly displays the not-implemented state (or falls back to the live `/about.json` catalog).
- **Explicit Demo Mode (`isDemoMode = true`)**: accessible via the **Demo mode (mocked data)** button on `ServerConfigScreen`, allowing full preview of every screen using `DemoFixtures` without depending on a live server.

---

## 2. Implemented Screens & User Flow

| Screen | File | Role |
|---|---|---|
| Server Configuration | `mobile/lib/screens/server_config_screen.dart` | Dynamic server URL input (`http://10.0.2.2:8080` on emulator), `/health` + `/about.json` check, access to Demo Mode. |
| Login | `mobile/lib/screens/login_screen.dart` | Email/password sign-in, `429 Retry-After` countdown handling, GitHub / Google OIDC buttons (vector icons). |
| Register | `mobile/lib/screens/register_screen.dart` | Account creation, language selector (`fr`/`en`), email verification dialog accepting either a raw token or full confirmation link (Mailpit). |
| Main Shell | `mobile/lib/screens/main_shell.dart` | 5-tab floating navigation bar: Home, Workflows, Services, Activity, Settings + Notifications shortcut. |
| Home | `mobile/lib/screens/home_screen.dart` | Execution summary, 2 pinned workflows, 2 recent executions, pull-to-refresh (`syncWithBackend`). |
| Workflows | `mobile/lib/screens/workflows_screen.dart` | Search, filters (All / Active / Paused), grouping by trigger service, active/paused toggle. |
| Workflow Detail | `mobile/lib/screens/workflow_detail_screen.dart` | Read-only Trigger → Condition → Reactions pipeline, execution stats, **Test (`dry-run`)** and **Run (`execute`)** buttons. |
| Execution Trace | `mobile/lib/screens/execution_log_screen.dart` | Trigger JSON payload, per-step status, duration, and detailed error message. |
| Services | `mobile/lib/screens/services_screen.dart` | Dynamic service list fetched from `/about.json` (and `/api/v1/services` once implemented server-side), with HTTP `501` status banner when OAuth2 is pending. |
| Service Detail | `mobile/lib/screens/service_detail_screen.dart` | Dynamically discovered actions & reactions + OAuth2 management (`/authorize`, `DELETE`). |
| Activity & Notifications | `mobile/lib/screens/activity_screen.dart`, `notifications_screen.dart` | Aggregated execution history (`GET /api/v1/workflows/{id}/logs`) with status filters. |
| Settings | `mobile/lib/screens/settings_screen.dart` | User profile (`GET /api/v1/auth/me`), 8-planet theme picker, light/dark mode, FR/EN language toggle, server URL, logout. |

---

## 3. Back-end Integration (OpenAPI v3 Contract)

### Connected & Operational Endpoints
- `GET /health` and `GET /about.json`: server health diagnostics + dynamic discovery of services, actions, and reactions (no hardcoded service names).
- `POST /api/v1/auth/register`, `POST /api/v1/auth/verify`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh` (automatic on `401`), `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`.
- `GET /api/v1/workflows`, `POST /api/v1/workflows/{id}/toggle`, `POST /api/v1/workflows/{id}/dry-run`, `POST /api/v1/workflows/{id}/execute`, `GET /api/v1/workflows/{id}/logs`.

### Client-Ready Endpoints Returning `501 Not Implemented` Server-Side
- `GET /api/v1/auth/oidc/{provider}` (GitHub / Google SSO).
- `GET /api/v1/services`, `GET /api/v1/services/{service}/authorize`, `DELETE /api/v1/services/{service}` (per-user OAuth2 linking — meanwhile, the live service catalog remains visible via `/about.json`).

### Server-Only Endpoints (Not Called by Mobile)
- `GET /api/v1/services/{service}/callback`: OAuth2 redirect handled by the external provider in the browser.
- `POST /api/v1/webhooks/github/{hook_id}`: inbound webhook called by GitHub.

---

## 4. Visual Identity, Accessibility & i18n

All brand identity explorations from Figma as well as the final implemented identity are archived as PDFs in `doc/mobile/brand/`:

- Exploratory proposals (Figma):
  - [`corporate_identity_mercury.pdf`](brand/corporate_identity_mercury.pdf)
  - [`corporate_identity_gizeh.pdf`](brand/corporate_identity_gizeh.pdf)
  - [`corporate_identity_vinland.pdf`](brand/corporate_identity_vinland.pdf)
- SOLAR directions (Figma):
  - [`corporate_identity_solar_orbites.pdf`](brand/corporate_identity_solar_orbites.pdf)
  - [`corporate_identity_solar_strates.pdf`](brand/corporate_identity_solar_strates.pdf)
  - [`corporate_identity_solar_eclipse.pdf`](brand/corporate_identity_solar_eclipse.pdf)
- Final selected identity (Flutter code, not on Figma):
  - [`corporate_identity_solar_final.pdf`](brand/corporate_identity_solar_final.pdf) — blue base `#234B89` / `#A8C8FF` + **8 planetary themes** (`Mercury`, `Venus`, `Earth`, `Mars`, `Jupiter`, `Saturn`, `Uranus`, `Neptune`) in light and dark mode.

---

## 5. Build, CI/CD & Tests

- **Android SDK & Build**: aligned with the CI Docker image `ghcr.io/cirruslabs/flutter:3.29.3` (`mobile/Dockerfile`), Gradle `8.10.2`, AGP `8.7.3`, Kotlin `2.0.21`, and JDK `21`.
- **Quality & Tests**:
  ```bash
  cd mobile
  dart format --output=none --set-exit-if-changed .
  flutter analyze
  flutter test
  ```
  - `7/7` widget/unit tests in `mobile/test/area_mobile_test.dart` (server → login → demo mode flow, 5-tab navigation, touch targets ≥ 48 dp, `429` rate-limit handling, FR/EN switch, 8 planetary themes, grouping by service).
