# Mobile Technical Choice — Flutter vs Kotlin vs React Native

> **Mobile Track (AREA)** — Summary from the Notion Hub (*Tech & POC Report — Front-end*, *Architecture & Technical Decisions*) and the PoCs built in `archives/poc/mobile/`.

---

## 1. Subject Requirements & Constraints

- **Android Mobile Client**: dynamic server URL configuration (`ServerConfigScreen`), workflow browsing and enable/disable toggling (**the visual node workflow builder is excluded from mobile and reserved for Web**).
- **Strict decoupling**: standalone client communicating with the FastAPI server through the exact same OpenAPI v3 contract as the Web client.
- **Accessibility (WCAG 2.1 AA)**: touch targets ≥ 48×48 dp, contrast ratios ≥ 4.5:1 (normal text) / ≥ 3:1 (large text & UI components), screen-reader semantics (TalkBack).
- **Internationalization (i18n)**: at least 2 languages (FR / EN) across the entire user journey.

---

## 2. Comparison of the 3 Options (State of the Art)

| Criterion | Option 1: Flutter (Dart) | Option 2: Kotlin (Jetpack Compose) | Option 3: React Native (TS) |
|---|---|---|---|
| **Performance & Scalability** | AOT-compiled to native ARM, dedicated rendering engine (Impeller), no JS bridge: consistent frame rate. Slightly larger APK (bundles the engine). | Pure native, maximum performance, direct access to all Android APIs. Android-only (iOS would require a Swift or KMP rewrite). | JS executed by Hermes, native views via JSI/Fabric (New Architecture). Good performance, but JS thread contention risk on dense screens. |
| **Security & OAuth2 / OIDC** | System browser + PKCE (`flutter_appauth` / browser flow), Android Keystore secure storage (`flutter_secure_storage`), pinning via `SecurityContext`. Plugin supply-chain must be tracked (`SEC-DEPS`). | AppAuth-Android (OpenID Foundation reference library), native Android Keystore & Network Security Config: most direct path. | `react-native-app-auth` (native AppAuth + PKCE), storage via `expo-secure-store` or `react-native-keychain`. Large `npm` dependency tree (wider `SEC-DEPS` surface). |
| **OpenAPI Contract / Typing** | Static typing & sound null-safety. Dart models aligned with Pydantic v2 / OpenAPI v3 (or generated via `openapi-generator` / `swagger_parser`). | Most mature: Kotlin `openapi-generator` (Retrofit/Ktor + `kotlinx.serialization`), end-to-end strong typing. | TypeScript: types derived directly from OpenAPI schema (`openapi-typescript`, `orval`), shareable with a TS Web client. |
| **Velocity & Learning Curve** | Fast hot reload / hot restart, single codebase (iOS comes nearly for free). Dart syntax close to Java/TS. | Steeper curve: Android lifecycle, Gradle, Compose. Zero code reuse for iOS. | Fast Refresh, JS/TS skills shared with Web, but manual assembly of multiple native modules and frequent native upgrade breakages. |
| **Ecosystem & Accessibility (WCAG)** | Rich `pub.dev` ecosystem, built-in i18n, `Semantics` tree wired to TalkBack and automated widget tests (`meetsGuideline`, target size, contrast). | Best native TalkBack support (Compose semantics), `strings.xml`, built-in Espresso & Lint checks. | `accessibilityRole` / `accessibilityLabel` / `accessibilityState`, `i18next`, a11y lint (`eslint-plugin-react-native-a11y`). Uneven quality across npm packages. |

---

## 3. Practical Proof of Concept (`archives/poc/mobile/`)

### PoC Protocol
- **Tested hypothesis**: build and run on an Android emulator the exact same realistic home screen (header, summary card, routine list with toggle switches, recent activity, bottom navigation bar) across all 3 stacks with identical accessibility semantics.
- **Repository scope**:
  - [`archives/poc/mobile/poc_mobile_flutter`](../../archives/poc/mobile/poc_mobile_flutter/lib/main.dart) (Flutter / Dart)
  - [`archives/poc/mobile/poc_mobile_kotlin`](../../archives/poc/mobile/poc_mobile_kotlin) (Kotlin / Jetpack Compose)
  - [`archives/poc/mobile/poc_mobile_reactnative/area`](../../archives/poc/mobile/poc_mobile_reactnative/area/App.tsx) (React Native / TypeScript)
- **Method**: same mockup, colors, static dataset, one main app file per stack, same accessibility landmarks (headings, switch labels, tab roles).
- **Scoped limitations of the PoC**: static screen; dynamic server connection, OpenAPI HTTP client, OIDC/PKCE auth, and i18n switching were then validated in the MVP app (`mobile/`).

---

## 4. Final Choice: Flutter

### Key Justifications
1. **Cross-platform eliminates Kotlin**: a Kotlin client would require maintaining a second Swift codebase for iOS at feature parity.
2. **Pure native performance is not critical**: mobile browses, controls (toggle, execute, dry-run), and monitors workflows without hosting the visual node editor (Web-only).
3. **Flutter over React Native (team expertise)**: a team member already has professional and hackathon experience with Flutter, ensuring higher velocity and fewer native integration regressions than React Native.
4. **Verifiable WCAG 2.1 AA accessibility**: `Semantics` + TalkBack + `flutter_test` allow automated verification of ≥ 48 dp touch targets and contrast ratios.

### Accepted Trade-offs & Rejected Alternatives
- **Accepted trade-offs**: explicit `Semantics` annotations on custom widgets, dependency tracking via `pubspec.lock` (`SEC-DEPS`).
- **Rejected alternatives**:
  - **Native Kotlin**: best native Android tooling, but the cost of a separate iOS client is prohibitive.
  - **React Native**: strong TS sharing with Web, but rejected due to lack of team experience.
