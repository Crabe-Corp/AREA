# Tech & POC Report — Front-end (Web & Mobile)

> **Milestone 1 (Plan)** — This document compares Web & Android Mobile options (including security), presents the practical proof of concept (POC), and justifies the final choice.
---
## 1. Requirements & Constraints to Cover (Subject Checklist)
- [ ] **Web Client**: Visual workflow builder (canvas, steps, or justified wizard), data mapping between nodes (`{{ trigger.key }}`), execution dashboard.
- [ ] **Android Mobile Client**: Dynamic server URL configuration, workflow monitoring and toggling (**the builder is excluded from mobile**).
- [ ] **Strict separation**: No full-stack framework mixing UI rendering and server business logic.
- [ ] **Accessibility (WCAG 2.1 AA)**: Level AA compliance on Web and Mobile + committed audit report (tool, screens, fixes, justified exceptions).
- [ ] **Internationalization (i18n)**: Minimum 2 languages across the entire main user journey (registration → creating an AREA).
---
## 2. Mobile Alternatives Comparison (State of the Art)
<table header-row="true">
<colgroup>
<col>
<col>
<col>
<col width="165.140625">
</colgroup>
<tr>
<td>Evaluation Criteria</td>
<td>Option 1: Flutter</td>
<td>Option 2: Kotlin</td>
<td>Option 3: React Native</td>
</tr>
<tr>
<td>**Performance & Scalability**</td>
<td>Dart code compiled AOT (native ARM), own rendering engine (Impeller), no JS bridge: stable fluidity. Heavier APK (embeds the engine). Scalability via layered architecture + state management (Riverpod, Bloc).</td>
<td>Pure native (Jetpack Compose), maximum performance and direct access to all Android APIs. Android only: iOS would require a rewrite (or KMP).</td>
<td>JavaScript executed by Hermes, rendered in native views; the New Architecture (JSI/Fabric), default in recent versions, removes the old async bridge. Good performance, but the JS thread can bottleneck on heavy screens.</td>
</tr>
<tr>
<td>**Security & OAuth2 / OIDC Auth**</td>
<td>`flutter_appauth` (AppAuth wrapper: system browser + **PKCE**, no WebView), `flutter_secure_storage` (encryption backed by Android Keystore), pinning possible via `SecurityContext`. Risk: dependency on third-party plugins to monitor (linked to SEC-DEPS).</td>
<td>AppAuth-Android (OpenID Foundation reference library), Android Keystore, Network Security Config for pinning: most direct and best-documented path.</td>
<td>`react-native-app-auth` (native AppAuth, PKCE, system browser), storage via `expo-secure-store` or `react-native-keychain` (Keystore). Pinning via third-party lib or native config. Very large npm dependency tree: larger supply chain surface (SEC-DEPS).</td>
</tr>
<tr>
<td>**OpenAPI Contract / Typing**</td>
<td>Dart: static typing and null-safety. Clients generated via `openapi-generator` (dart-dio) or `swagger_parser`, with `build_runner`. Dart generator quality slightly less mature: to be validated in PoC.</td>
<td>Most mature: `openapi-generator` Kotlin (Retrofit/Ktor + kotlinx.serialization), end-to-end strong typing.</td>
<td>TypeScript: types derived directly from the spec (`openapi-typescript`, `orval`), great ergonomics. Typing checked at compile time only; reusable with a TypeScript web client.</td>
</tr>
<tr>
<td>**Velocity & Learning Curve**</td>
<td>Hot reload, single codebase (iOS as an almost free bonus). Dart close to Java/TS. Requires learning the widget tree and state management.</td>
<td>Steeper curve: Android lifecycle, Gradle, Compose. No reuse for iOS. Excellent tooling (Android Studio) but heavy emulator.</td>
<td>Fast Refresh, JS/TS skills shared with web. Need to assemble several pieces manually (navigation, icons, safe areas); version upgrades and native modules are a frequent source of breakage.</td>
</tr>
<tr>
<td>**Ecosystem & Accessibility (WCAG)**</td>
<td>Rich pub.dev; official i18n (`flutter_localizations`/`intl`, ARB files). Accessibility via the `Semantics` tree connected to TalkBack; custom widgets must be annotated manually. Automated tests possible (`meetsGuideline`: target size, contrast, labels) + Accessibility Scanner.</td>
<td>Best native TalkBack support (Compose semantics), strings.xml for i18n, built-in Espresso accessibility checks and Lint.</td>
<td>`accessibilityRole` / `accessibilityLabel` / `accessibilityState` props mapped to native views (TalkBack), i18n via `i18next`, a11y lint (`eslint-plugin-react-native-a11y`) + Accessibility Scanner. Huge npm ecosystem but uneven quality.</td>
</tr>
</table>
## 2.1 Practical Proof (PoC) - Mobile
- **Hypothesis / critical point tested**: a single realistic home page (header, call-to-action card, toggleable routines list, recent activity, 4-tab navigation bar) can be built and launched on an Android emulator with each of the three technologies, with the same accessibility semantics. This covers the subject's mobile client needs: listing, toggling, and monitoring workflows.
- **Git branch / folder**: `poc/mobile` branch, folders `poc/mobile/poc_mobile_flutter`, `poc/mobile/poc_mobile_kotlin`, and `poc/mobile/poc_mobile_reactnative`.
- **Protocol**: same mockup, same colors, same hardcoded data, a single application code file per tech, same accessibility elements (headings, switch labels, tab roles).
- **PoC limitations**: static screen. OIDC/PKCE authentication, OpenAPI client generation, and i18n were not tested here; they will be validated before the MVP.
## 2.2 Final Choice & Trade-offs - Mobile
- **Selected stack**: **Flutter** (Dart), targeting Android, potentially iOS as a bonus.
- **Justification of choice**:
	1. **Cross-platform is required, which rules out Kotlin.** The product could be published on app stores after the project. With Kotlin, publishing on iOS would require a second client in Swift, meaning **two codebases to maintain in parallel** for identical features. Flutter and React Native avoid this duplication.
	2. **Native performance is not a requirement.** The mobile client views and toggles workflows: the builder is excluded from mobile. This reinforces choosing cross-platform over raw performance.
	3. **Flutter over React Native: team proficiency.** One team member has already used Flutter in a company setting and participated in a hackathon aimed at assessing the feasibility of an internal mobile app. That challenge raised the question: "Which stack should we use for the front-end?" Flutter won by an overwhelming majority following the end-of-Hackathon demos. Indeed, if a retirement savings giant like AG2R LA MONDIALE develops its mobile front-end in Flutter, why shouldn't we?
	4. **Accessibility remains achievable.** `Semantics` + TalkBack + `meetsGuideline` enable a verifiable WCAG AA audit, even though it requires more manual work than native Compose.
- **Accepted Trade-offs & Limitations**:
	- Less native accessibility than Compose: `meetsGuideline` tests in CI + documented TalkBack audit.
	- OIDC auth and token storage via third-party plugins: system browser + PKCE, versions pinned in `pubspec.lock`.
	- Less mature Dart OpenAPI generators: generation PoC planned before the MVP.
	- No iOS build without macOS/Xcode: iOS remains a subject bonus.
- **Rejected alternatives**:
	- **Native Kotlin**: better on security, OpenAPI, and native accessibility, but rejected due to the cost of a second iOS client.
	- **React Native**: serious contender (TypeScript shareable with web, larger ecosystem), rejected for this project due to lack of team experience.
## 2.3 Result
![](https://prod-files-secure-euc1.s3.eu-central-1.amazonaws.com/df1e0947-4cd7-811f-af1c-000362f4d960/681eeac3-f456-4a8e-87e1-a190b519b943/image.png?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=ASIAZI2LB4665MV6YXR4%2F20261201%2Feu-central-1%2Fs3%2Faws4_request&X-Amz-Date=20261201T102344Z&X-Amz-Expires=3600&X-Amz-Security-Token=IQoJb3JpZ2luX2VjEGkaDGV1LWNlbnRyYWwtMSJHMEUCIQCTZDsrrgN3rCo%2FFTvHO5%2FsjgVpdpZlgXS8lkaMURP5ZAIgajLYptaY5miQ1AVltxcK6bs67H7%2BJl8BAewV10L8ky0qggQIMhAAGgw2Mzc0MjMxODM4MDUiDHd0eKSmUsfe8EyysirfA%2F7Z6b%2FOlBS6d2NHkILP%2B9CuF1vFpzrEcWaTUt7ysYhkdgUx8D5lG0PDQ8TyJTJYtlaO1ljfc8L7jds31kgkCyZM%2FYl0PXHN4XuqAAiqqMMDUU3ci2XVtKcQAaBtWD9%2FkHg4qr%2FgspJ%2BukUECP2B%2Bhghomgge8AwmFeNzVREpoE%2FwKb11n05gs6oiH%2Be3nBgUqCgPicYihLIzNHycbEoFjqQLjzoiOMiUrgijM2bfcllsUBqhbuvSxt7H8WdhaVHGL8zLG3G0uhtUnqjsYNfjFKeV7GGKNlH3XBUPTyV1ErjZ05WXLh7FxMfpHqCPX1cml%2FOqrsLr0DWIS2%2F4%2F1C5F8NYUW7UjZFGENn3JgDeanLm4HEgo8ZCEIgigK9DgGa8eb6LnQYbK2bWSw9mCvYaaimDVTCjKhMBtbIO5k%2Bt%2BT7ddRHFMvMVZsw9hoAGrJ781mv39T0uRUQtJI5MsvbPODiO7onZdgcxntqpB0dxaXEjVXFIXdyxYQE3wzzY2b%2BPvLSX7U%2F66s3z82XD1qUX5MyZEBHki2evtxXJMH1xsjLwSA%2F8%2BCUUYgC3a%2Fxutk8O9pkaCxpb05ibmmh8HACqgVQDOAdjkb3USMkziRfVcn0RFR4bKiTP%2FWLaS7avlZ9MJKjutgGOqUB2%2BeaG02HEYIwqT1apVXW9Vu6m55Y%2BriGI%2BThxJXgUrJ%2BGsbbjveqkKzpqRjwFOqN15ua2Vosgey2aE8fn9XoBSgHgq79QxJJ5F9pxxSJCtCG3aDPj%2B6eHJBTKahBcZltyBMKdVg%2BdnaYFG6hIt9I3Kv%2BQdGM4mDO11Pbi9q%2BdedMeomT2Q7GSK0xi8oMPxfWLEQ3rd1kpXIqy5s1UgAKjWikflf7&X-Amz-Signature=a967885e55a9f97d6e8033eb5b38e24e8eb706b5b9227aba5890539bb765b491&X-Amz-SignedHeaders=host&x-amz-checksum-mode=ENABLED&x-id=GetObject#notion_record=block.425e0947-4cd7-80c0-9fe3-e6355589f067.df1e0947-4cd7-811f-af1c-000362f4d960)
![](https://prod-files-secure-euc1.s3.eu-central-1.amazonaws.com/df1e0947-4cd7-811f-af1c-000362f4d960/d9ab331a-4423-4b76-bf3f-cfb61842afbe/image.png?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=ASIAZI2LB4665MV6YXR4%2F20261201%2Feu-central-1%2Fs3%2Faws4_request&X-Amz-Date=20261201T102344Z&X-Amz-Expires=3600&X-Amz-Security-Token=IQoJb3JpZ2luX2VjEGkaDGV1LWNlbnRyYWwtMSJHMEUCIQCTZDsrrgN3rCo%2FFTvHO5%2FsjgVpdpZlgXS8lkaMURP5ZAIgajLYptaY5miQ1AVltxcK6bs67H7%2BJl8BAewV10L8ky0qggQIMhAAGgw2Mzc0MjMxODM4MDUiDHd0eKSmUsfe8EyysirfA%2F7Z6b%2FOlBS6d2NHkILP%2B9CuF1vFpzrEcWaTUt7ysYhkdgUx8D5lG0PDQ8TyJTJYtlaO1ljfc8L7jds31kgkCyZM%2FYl0PXHN4XuqAAiqqMMDUU3ci2XVtKcQAaBtWD9%2FkHg4qr%2FgspJ%2BukUECP2B%2Bhghomgge8AwmFeNzVREpoE%2FwKb11n05gs6oiH%2Be3nBgUqCgPicYihLIzNHycbEoFjqQLjzoiOMiUrgijM2bfcllsUBqhbuvSxt7H8WdhaVHGL8zLG3G0uhtUnqjsYNfjFKeV7GGKNlH3XBUPTyV1ErjZ05WXLh7FxMfpHqCPX1cml%2FOqrsLr0DWIS2%2F4%2F1C5F8NYUW7UjZFGENn3JgDeanLm4HEgo8ZCEIgigK9DgGa8eb6LnQYbK2bWSw9mCvYaaimDVTCjKhMBtbIO5k%2Bt%2BT7ddRHFMvMVZsw9hoAGrJ781mv39T0uRUQtJI5MsvbPODiO7onZdgcxntqpB0dxaXEjVXFIXdyxYQE3wzzY2b%2BPvLSX7U%2F66s3z82XD1qUX5MyZEBHki2evtxXJMH1xsjLwSA%2F8%2BCUUYgC3a%2Fxutk8O9pkaCxpb05ibmmh8HACqgVQDOAdjkb3USMkziRfVcn0RFR4bKiTP%2FWLaS7avlZ9MJKjutgGOqUB2%2BeaG02HEYIwqT1apVXW9Vu6m55Y%2BriGI%2BThxJXgUrJ%2BGsbbjveqkKzpqRjwFOqN15ua2Vosgey2aE8fn9XoBSgHgq79QxJJ5F9pxxSJCtCG3aDPj%2B6eHJBTKahBcZltyBMKdVg%2BdnaYFG6hIt9I3Kv%2BQdGM4mDO11Pbi9q%2BdedMeomT2Q7GSK0xi8oMPxfWLEQ3rd1kpXIqy5s1UgAKjWikflf7&X-Amz-Signature=ecfcc81ad670b302618d83ff49f039ad463772fe8ec0c7515c97125718927ab5&X-Amz-SignedHeaders=host&x-amz-checksum-mode=ENABLED&x-id=GetObject#notion_record=block.428e0947-4cd7-8074-bc82-e123bae1b632.df1e0947-4cd7-811f-af1c-000362f4d960)
## 3. Web Alternatives Comparison (State of the Art)
<table header-row="true">
<tr>
<td>Evaluation Criteria</td>
<td>Option 1: React + Vite (TS)</td>
<td>Option 2: Angular (TS)</td>
<td>Option 3: Svelte 5 + Vite (TS)</td>
</tr>
<tr>
<td>**Performance & Scalability**</td>
<td>Ultra-fast build (Vite), performant Virtual DOM. Modular architecture that scales very well if conventions (state, routing) are framed from the start.</td>
<td>Very robust for team scalability thanks to its strict architecture. Heavier initial bundle and longer compilation times than Vite.</td>
<td>Best raw performance (compiled without Virtual DOM, very light bundle). Smooth scalability on small/medium projects, less battle-tested on very large apps.</td>
</tr>
<tr>
<td>**Security & OAuth2 / OIDC Auth**</td>
<td>Native JSX escaping against XSS. Mature OIDC libs (`oidc-client-ts`) and clean token management via HTTP interceptors (Axios/Fetch).</td>
<td>**Very strong**: strict native `DomSanitizer` (XSS), built-in CSRF protection, native HTTP interceptors, and solid OIDC libs (`angular-auth-oidc-client`).</td>
<td>Native template escaping against XSS. Few dedicated OIDC wrappers: requires integrating `oidc-client-ts` manually in vanilla TS.</td>
</tr>
<tr>
<td>**OpenAPI Contract / Typing**</td>
<td>Excellent TypeScript support. Smooth generation of types and API calls with `openapi-typescript` paired with `TanStack Query`.</td>
<td>Native and mandatory TypeScript. `openapi-generator` directly generates Angular Services and typed models ready to be injected.</td>
<td>Good TypeScript support. Compatible with `openapi-typescript` and native `fetch`, but less dedicated tooling compared to React or Angular.</td>
</tr>
<tr>
<td>**Velocity & Learning Curve**</td>
<td>Fast onboarding and very high velocity, but requires initial time to choose and assemble building blocks (router, forms, state).</td>
<td>Steeper learning curve (RxJS, dependency injection, boilerplate), which slows down MVP startup but limits technical debt.</td>
<td>Very gentle: concise syntax, little boilerplate, and intuitive reactivity (`$state`). Enables very fast prototyping and iteration.</td>
</tr>
<tr>
<td>**Ecosystem & Accessibility (WCAG)**</td>
<td>Largest on the market. Reference for workflow builders (`React Flow`) and WCAG AA accessibility (`Radix UI`, `Shadcn/ui`, `React Aria`) + `react-i18next`.</td>
<td>*Angular CDK (a11y)* and *Angular Material* natively guarantee WCAG AA level. On the other hand, fewer turnkey libs for a workflow editor.</td>
<td>Smaller ecosystem. `Svelte Flow` exists for the builder and `Bits UI` / `Melt UI` cover accessibility, but with fewer ready-to-use components.</td>
</tr>
</table>
## 3.1 Practical Proof (PoC) - Web
- **Hypothesis / Critical point tested**: Dashboard rendering and creation of *Action → REAction* routines under the **neuille** art direction at equal scope on **React 19 + Vite**, **Svelte 5**, and **Angular 22** (reactivity, bundle size, and build speed).
- **POC Git Branch / Folder**: `poc/web`
- **What was tested & observed**: **React + Vite** offers the fastest build (**185 ms** vs **296 ms** Svelte and **4.02 s** Angular) with only **24 dependencies** (vs **249** on Angular, which also raises `EBADENGINE` warnings on Node 25). React's limitation: heavier bundle than Svelte (**73.7 kB** vs **25.9 kB** gzip) and unopinionated structure, compensated by `React.lazy` and a strict modular layout.<br><br>
---
## 3.2 Final Choice & Trade-offs - Web
- **Selected stack**: *React + TypeScript + Vite*
- **Justification of choice**: You can find the entire approach that led us to choose this technology in the file: `poc\web\Technical_choice.md`
- **Accepted Trade-offs & Limitations**: React slightly increases the initial bundle size with its Virtual DOM (~74 kB gzip vs ~26 kB for Svelte), requires assembling and structuring third-party libraries ourselves (routing, forms, API cache), and demands discipline with Hooks to avoid unnecessary re-renders.
## 3.3 Result
![](https://prod-files-secure-euc1.s3.eu-central-1.amazonaws.com/df1e0947-4cd7-811f-af1c-000362f4d960/4f7945a4-08bd-4758-8bd2-2fc0f4f8f859/image.png?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=ASIAZI2LB4665MV6YXR4%2F20261201%2Feu-central-1%2Fs3%2Faws4_request&X-Amz-Date=20261201T102344Z&X-Amz-Expires=3600&X-Amz-Security-Token=IQoJb3JpZ2luX2VjEGkaDGV1LWNlbnRyYWwtMSJHMEUCIQCTZDsrrgN3rCo%2FFTvHO5%2FsjgVpdpZlgXS8lkaMURP5ZAIgajLYptaY5miQ1AVltxcK6bs67H7%2BJl8BAewV10L8ky0qggQIMhAAGgw2Mzc0MjMxODM4MDUiDHd0eKSmUsfe8EyysirfA%2F7Z6b%2FOlBS6d2NHkILP%2B9CuF1vFpzrEcWaTUt7ysYhkdgUx8D5lG0PDQ8TyJTJYtlaO1ljfc8L7jds31kgkCyZM%2FYl0PXHN4XuqAAiqqMMDUU3ci2XVtKcQAaBtWD9%2FkHg4qr%2FgspJ%2BukUECP2B%2Bhghomgge8AwmFeNzVREpoE%2FwKb11n05gs6oiH%2Be3nBgUqCgPicYihLIzNHycbEoFjqQLjzoiOMiUrgijM2bfcllsUBqhbuvSxt7H8WdhaVHGL8zLG3G0uhtUnqjsYNfjFKeV7GGKNlH3XBUPTyV1ErjZ05WXLh7FxMfpHqCPX1cml%2FOqrsLr0DWIS2%2F4%2F1C5F8NYUW7UjZFGENn3JgDeanLm4HEgo8ZCEIgigK9DgGa8eb6LnQYbK2bWSw9mCvYaaimDVTCjKhMBtbIO5k%2Bt%2BT7ddRHFMvMVZsw9hoAGrJ781mv39T0uRUQtJI5MsvbPODiO7onZdgcxntqpB0dxaXEjVXFIXdyxYQE3wzzY2b%2BPvLSX7U%2F66s3z82XD1qUX5MyZEBHki2evtxXJMH1xsjLwSA%2F8%2BCUUYgC3a%2Fxutk8O9pkaCxpb05ibmmh8HACqgVQDOAdjkb3USMkziRfVcn0RFR4bKiTP%2FWLaS7avlZ9MJKjutgGOqUB2%2BeaG02HEYIwqT1apVXW9Vu6m55Y%2BriGI%2BThxJXgUrJ%2BGsbbjveqkKzpqRjwFOqN15ua2Vosgey2aE8fn9XoBSgHgq79QxJJ5F9pxxSJCtCG3aDPj%2B6eHJBTKahBcZltyBMKdVg%2BdnaYFG6hIt9I3Kv%2BQdGM4mDO11Pbi9q%2BdedMeomT2Q7GSK0xi8oMPxfWLEQ3rd1kpXIqy5s1UgAKjWikflf7&X-Amz-Signature=842062ad98486538a19c3ece8a1c80d888415022a1559d2ffcbfbe4c31f73c06&X-Amz-SignedHeaders=host&x-amz-checksum-mode=ENABLED&x-id=GetObject#notion_record=block.425e0947-4cd7-80a6-a9ee-c4d230749b30.df1e0947-4cd7-811f-af1c-000362f4d960)
