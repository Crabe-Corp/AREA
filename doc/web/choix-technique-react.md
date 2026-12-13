# Web Technical Choice - React 19 + Vite 8 vs Svelte 5 vs Angular 22

> **Web Team (AREA)** — Summary based on the PoC report [`poc/web/Technical_choice.md`](../../poc/web/Technical_choice.md) and the architecture decisions adopted for the production Web client (`frontend/src/web/`).

---

## 1. Requirements & Constraints

- **Visual Workflow Builder reserved for Web**: unlike the mobile client, the Web client hosts the full node-based editor (Trigger, **IF/ELSE** Condition, chained REActions, `{{ trigger.* }}` interpolation, `dry-run` testing, and preflight diagnostics).
- **Dynamic discovery & OpenAPI v3 contract**: service discovery via `GET /about.json`, JWT + OIDC authentication, OAuth2 / API key service connections (`MVP-09`), and real-time execution tracking (`MVP-10` / `MVP-11`).
- **Accessibility (WCAG 2.1 AA)**: full keyboard navigation, ARIA semantics (`tablist`, `menu`, `alert`, `aria-live="polite"`), `>= 44px` touch targets, colorblind-safe AA contrasts, and root `font-size` scaling without CSS `zoom`.
- **Internationalization (i18n)**: bilingual **FR / EN** interface driven 100% by typed JSON dictionaries (`fr.json`, `en.json`).

---

## 2. Comparison of the 3 Candidates (PoC Benchmarks in `poc/web/`)

The metrics below come from the three iso-functional PoCs built in `poc/web/` (`React_vite`, `Svelte_vite`, `Angular`):

| Criterion | Option 1: React 19 + TypeScript + Vite 8 | Option 2: Svelte 5 + Vite 8 | Option 3: Angular 22 (CLI) |
|---|---|---|---|
| **Production build (PoC)** | **185 ms** (`tsc -b && vite build`) | 296 ms (`vite build`) | 4,024 ms (`ng build`) |
| **`node_modules` packages (PoC)** | **24 packages** | 40 packages | 249 packages |
| **JS Bundle (gzip)** | 73.7 kB | **25.9 kB** | 55.5 kB |
| **Node Editor (Workflow Builder)** | **`@xyflow/react` (React Flow)**: industry standard for conditional workflow graphs | Ecosystem still migrating Svelte 4 → 5, fewer mature options | Fewer turnkey graph-editing primitives |
| **Typing & DX** | End-to-end TSX checked by `tsc` + `eslint --max-warnings 0` | Proprietary `.svelte` templates | Strict Node/TypeScript coupling (`EBADENGINE`) |
| **3D Rendering & Accessibility** | `three` (WebGL) + custom ARIA primitives | Possible, lower team familiarity | Heavier Docker build footprint |

---

## 3. Final Decision: React 19 + TypeScript + Vite 8

### Key Justifications

1. **Best fit for the Visual Workflow Builder (`@xyflow/react` v13)**: React Flow natively provides custom nodes (`FlowNodes.tsx`), conditional **THEN / ELSE** edges, zoom/panning, resizing, and context menus required for the MVP-18 editor.
2. **CI/CD & Docker build efficiency**: `tsc -b && vite build` compiles the production bundle in under a second inside `node:22.13.0-alpine3.21` before serving static assets via `nginx:1.27.3-alpine`.
3. **Strict OpenAPI contract typing**: backend Pydantic v2 schemas (`WorkflowResponse`, `ServiceConnectionStatus`, `ExecutionLogResponse`, `HookResponse`) are mirrored in `src/types/api.ts`, verified statically by `tsc --noEmit` and unit-tested with `Vitest`.
4. **3D rendering & accessible Design System**: direct `three` integration (`SunBackground.tsx`) with zero heavy UI-framework lock-in, paired with custom semantic CSS tokens (`tokens.css`) tailored for WCAG 2.1 AA.
5. **Team velocity**: immediately productive for all contributors during code reviews and feature integration.

### Accepted Trade-offs & Rejected Alternatives

- **Accepted trade-offs**: explicit bundle splitting (`React.lazy` per view + separate chunks for `@xyflow/react` and `three`), and maintaining a lightweight typed HTTP client without heavy runtime dependencies.
- **Rejected alternatives**:
  - **Angular 22**: excessive tooling overhead (`249` packages, `21.7×` slower PoC build) for a containerized `client_web` microservice.
  - **Svelte 5**: very compact bundle, but transitioning third-party ecosystem and lower team familiarity.
