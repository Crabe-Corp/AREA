# Technical Documentation - AREA Mobile Client (Flutter)

> **Current state**: functional Android mobile application on emulator and physical devices, connected to operational FastAPI back-end endpoints (including Google OIDC + PKCE S256 and `SEC-AUTH` brute-force protection), with strict separation between **Real Mode** and **Demo Mode** (mocked data).

---

## 1. Overview & Architecture

The application follows a lightweight 3-layer architecture under `mobile/lib/`:

1. **Presentation (`screens/`, `widgets/`, `theme/`, `l10n/`, `assets/icons/`)**: Material 3 screens, 5-tab floating navigation bar (`MainShell`), dynamic `SolarTheme` (8 planets × Light/Dark), vector SVG logos (`flutter_svg`: `github.svg`, `google.svg`, `solar_orbit.svg`), and official Flutter internationalization (`flutter_localizations` + `intl`, `.arb` files generated via `l10n.yaml`).
2. **Application State (`app.dart`)**: `AreaAppState` (`ChangeNotifier`) exposed via `AreaAppScope` (`InheritedNotifier`), managing back-end sync, explicit HTTP `501` detection, Demo Mode isolation, active planet palette, and active locale.
3. **Data, Networking & Security (`models/api_models.dart`, `services/area_api_client.dart`)**: typed HTTP client aligned with the OpenAPI v3 contract, featuring automatic JWT refresh on `401`, PKCE S256 generation (`package:crypto`), and `HTTP 429` (`Retry-After`) rate-limit handling.

### Architecture & Navigation Diagrams

- [Application architecture (draw.io)](schemas/mobile-architecture.drawio) · [PNG preview](schemas/mobile-architecture.drawio.png)
- [User journey & navigation (draw.io)](schemas/mobile-navigation-flow.drawio) · [PNG preview](schemas/mobile-navigation-flow.drawio.png)

![Flutter Mobile Architecture](schemas/mobile-architecture.drawio.png)

![Mobile User Journey](schemas/mobile-navigation-flow.drawio.png)

### Strict Real Mode vs Demo Mode Separation
- **Default (`isDemoMode = false`)**: the app displays **zero mocked data**. If a back-end endpoint returns `501 Not Implemented`, the corresponding screen explicitly displays the not-implemented state (while preserving the live catalog discovered from `/about.json`).
- **Explicit Demo Mode (`isDemoMode = true`)**: accessible only via the **Demo mode (mocked data)** button on `ServerConfigScreen`, allowing full UI preview using `DemoFixtures` with zero network requests.

---

## 2. Implemented Screens & User Flow

| Screen | File | Role |
|---|---|---|
| Server Configuration | `mobile/lib/screens/server_config_screen.dart` | Dynamic server URL input (`http://10.0.2.2:8080` default on emulator), live `/health` + `/about.json` check, access to Demo Mode. |
| Login | `mobile/lib/screens/login_screen.dart` | Email/password sign-in, `HTTP 429 Retry-After` banner & countdown, Google OIDC via system browser + PKCE S256 + loopback callback (`127.0.0.1:<port>/callback`) and manual fallback. |
| Register | `mobile/lib/screens/register_screen.dart` | Account creation, language selector (`fr`/`en`), email verification dialog accepting either a raw token or full confirmation link (Mailpit). |
| Main Shell | `mobile/lib/screens/main_shell.dart` | 5-tab floating navigation bar (WCAG ≥ 48 dp targets): Home, Workflows, Services, Activity, Settings + Notifications shortcut. |
| Home | `mobile/lib/screens/home_screen.dart` | Execution summary, 2 pinned workflows, 2 recent executions, dedicated states (loading / empty / offline), pull-to-refresh (`syncWithBackend`). |
| Workflows | `mobile/lib/screens/workflows_screen.dart` | Search, filters (All / Active / Paused), grouping by trigger service, active/paused toggle (`CompactToggle`). |
| Workflow Detail | `mobile/lib/screens/workflow_detail_screen.dart` | Read-only Trigger → Condition → Reactions pipeline (node editing reserved for Web), execution stats, **Test (`dry-run`)** and **Execute (`execute`)** buttons. |
| Execution Trace | `mobile/lib/screens/execution_log_screen.dart` | Trigger JSON payload, per-step status (`step_results`), duration, and detailed error message. |
| Services | `mobile/lib/screens/services_screen.dart` | Dynamic service catalog discovered from `/about.json` & `/api/v1/services` (zero hardcoded service names), pull-to-refresh, and **+ Add OAuth2 service** action. |
| Service Detail & Config | `mobile/lib/screens/service_detail_screen.dart`, `mobile/lib/widgets/service_config_sheets.dart` | Dynamically discovered actions & reactions, full OAuth2 config (`GET/PUT /oauth-config`), system browser OAuth2 connect + callback completion (`/authorize`, `/callback`), API key credentials (`POST /credentials`), and disconnect (`DELETE`). |
| Activity & Notifications | `mobile/lib/screens/activity_screen.dart`, `notifications_screen.dart` | Aggregated execution history (`GET /api/v1/workflows/{id}/logs`) with status filters and notifications center. |
| Settings | `mobile/lib/screens/settings_screen.dart` | User profile (`GET /api/v1/auth/me`), 8-planet theme picker, light/dark mode, FR/EN language toggle, editable server URL, logout. |

---

## 3. Authentication Security (`SEC-AUTH`)

- **System browser OIDC (RFC 8252)**: the app uses **no embedded WebView**. The authorization URL is opened in Android's system browser via `MethodChannel('area/browser')`.
- **PKCE S256 (`package:crypto`)**: on each OIDC login, `PkcePair.generate()` creates a cryptographically random 64-character `code_verifier` (`Random.secure()`) and computes its Base64URL-encoded `SHA-256` digest (`code_challenge`).
- **Loopback callback capture & anti-replay**: an ephemeral local HTTP server listens on `127.0.0.1:<port>/callback` to capture `code` and `state` automatically before exchanging the code with the back-end (which enforces the `redirect_uri` allow-list, single-use `state`, and `code_verifier`).
- **Brute-force protection (`HTTP 429`)**: `AreaApiClient` raises `RateLimitException(retryAfterSeconds)` from the `Retry-After` header; `LoginScreen` temporarily disables sign-in with a live countdown.

---

## 4. Back-end Integration (OpenAPI v3 Contract)

### Connected & Operational Endpoints
- **Discovery & health**: `GET /health`, `GET /about.json` (100% dynamic discovery of services, actions, and reactions).
- **Local auth & sessions**: `POST /api/v1/auth/register`, `POST /api/v1/auth/verify`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh` (automatic on `401`), `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`.
- **OIDC auth (PKCE S256)**: `GET /api/v1/auth/oidc/{provider}/authorize`, `POST /api/v1/auth/oidc/{provider}` (live with Google; client-ready for GitHub once enabled server-side).
- **Services, OAuth2 & API keys**: `GET /api/v1/services`, `GET /api/v1/services/{service}/oauth-config`, `PUT /api/v1/services/{service}/oauth-config`, `GET /api/v1/services/{service}/authorize`, `GET /api/v1/services/{service}/callback`, `POST /api/v1/services/{service}/credentials`, `DELETE /api/v1/services/{service}` (AES-256-GCM encrypted at rest).
- **Workflows & executions**: `GET /api/v1/workflows`, `POST /api/v1/workflows/{id}/toggle`, `POST /api/v1/workflows/{id}/preflight`, `POST /api/v1/workflows/{id}/dry-run`, `POST /api/v1/workflows/{id}/execute`, `GET /api/v1/workflows/{id}/logs`.

### Server-Only Endpoints (Not Called by Mobile)
- `POST /api/v1/workflows/{id}/hook/rotate-secret`: webhook secret rotation managed server/Web-side.
- `POST /api/v1/webhooks/github/{hook_id}`: inbound webhook called directly by GitHub.

---

## 5. Visual Identity, Accessibility & Internationalization

### Dependencies & i18n
- **Runtime dependencies (`mobile/pubspec.yaml`)**: `http`, `crypto`, `flutter_svg`, `flutter_localizations`, `intl` (minimal footprint with no unnecessary native Android plugins).
- **Internationalization (`l10n.yaml`)**: strings are externalized in `mobile/lib/l10n/app_fr.arb` and `mobile/lib/l10n/app_en.arb`, compiled via `flutter gen-l10n` (`synthetic-package: false`) into `AppLocalizations` and wired into `MaterialApp`. Adding another language only requires adding a new `.arb` file.

### Brand Identity PDFs
All graphic proposals explored in Figma as well as the final implemented identity are archived in `doc/mobile/brand/`:

- Exploratory proposals (Figma):
  - [`corporate_identity_mercury.pdf`](brand/corporate_identity_mercury.pdf)
  - [`corporate_identity_gizeh.pdf`](brand/corporate_identity_gizeh.pdf)
  - [`corporate_identity_vinland.pdf`](brand/corporate_identity_vinland.pdf)
- SOLAR directions (Figma):
  - [`corporate_identity_solar_orbites.pdf`](brand/corporate_identity_solar_orbites.pdf)
  - [`corporate_identity_solar_strates.pdf`](brand/corporate_identity_solar_strates.pdf)
  - [`corporate_identity_solar_eclipse.pdf`](brand/corporate_identity_solar_eclipse.pdf)
- Final retained identity (Flutter implementation, not in Figma):
  - [`corporate_identity_solar_final.pdf`](brand/corporate_identity_solar_final.pdf) - blue base `#234B89` / `#A8C8FF` + **8 planet themes** (`Mercury`, `Venus`, `Earth`, `Mars`, `Jupiter`, `Saturn`, `Uranus`, `Neptune`) in light and dark modes.

---

## 6. Docker APK Build, CI/CD & Tests

- **SDK & Android Build**: aligned with CI Docker image `ghcr.io/cirruslabs/flutter:3.29.3` (`mobile/Dockerfile`, copying `pubspec.yaml`, `l10n.yaml`, `lib/l10n/`, `lib/`, `android/`, and `assets/`), Gradle `8.10.2`, AGP `8.7.3`, Kotlin `2.0.21`, and JDK `21`.
- **Docker Release APK Compilation**:
  ```bash
  docker compose --profile mobile build client_mobile
  docker compose --profile mobile up --exit-code-from client_mobile client_mobile
  ```
  Builds `build/app/outputs/flutter-apk/app-release.apk` (`22.6 MB`) and copies it to the shared `/apk/client.apk` volume (served at `http://localhost:8081/client.apk`).
- **Quality & Tests**:
  ```bash
  cd mobile
  dart format --output=none --set-exit-if-changed .
  flutter analyze
  flutter test
  ```
  - `7/7` widget/unit tests in `mobile/test/area_mobile_test.dart` (server → login → demo mode flow, 5-tab navigation, ≥ 48 dp touch targets, `429` rate-limit UI, FR/EN switch, 8 planet themes, service grouping).
