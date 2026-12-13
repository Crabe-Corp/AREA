# Brand Guidelines & Visual Identity — Solar Web

> **Art Direction: Solar** — A minimalist, high-contrast interface designed for visual automation, sharing the same core tokens as the mobile client and enhanced with an interactive WebGL 3D sun backdrop on the home page.

---

## 1. Color Palette (`frontend/src/web/src/styles/tokens.css`)

### Dark Mode (default) & Light Mode

| Semantic Role | CSS Token | Dark Mode (`[data-theme='dark']`) | Light Mode (`[data-theme='light']`) |
|---|---|---|---|
| **Primary (Accent)** | `--color-primary` | `#A8C8FF` | `#234B89` |
| **On Primary** | `--color-on-primary` | `#101824` | `#FFFFFF` |
| **Primary Container** | `--color-primary-container` | `#273C59` | `#E3ECFA` |
| **Background** | `--color-bg` | `#101824` | `#F4F7FC` |
| **Surface (Cards / Panels)** | `--color-surface` | `#1B2738` | `#FFFFFF` |
| **On Surface (Primary Text)** | `--color-on-surface` | `#EDF3FC` | `#172338` |
| **Secondary Text** | `--color-secondary-text` | `#B8C7D9` | `#4C5B70` |
| **Outline / Border** | `--color-outline` | `#8798B0` | `#6D7B8E` |

### Colorblind-Safe Status Palette (`StatusBadge.tsx`)

No status relies solely on color: every badge pairs a **dedicated SVG icon + explicit text label + WCAG AA contrast**.

| State | Token | Dark | Light |
|---|---|---|---|
| **Success (`success`)** | `--color-success` | `#83CAE3` | `#205C78` |
| **Error (`failed`)** | `--color-error` | `#E0ADEB` | `#773D82` |
| **Running (`running`)** | `--color-running` | `#F2CE84` | `#795200` |

---

## 2. Typography, Spacing & Motion

- **Font family** (`--font-sans`): `'Roboto', Arial, system-ui, -apple-system, sans-serif`.
- **Accessible text scaling**: controlled via `html[data-font-scale]` (`100%` = `15px`, `115%` = `17.25px`, `130%` = `19.5px`) without CSS `zoom` so React Flow coordinates remain exact.
- **Spacing scale**: `--space-1` (`4px`), `--space-2` (`8px`), `--space-3` (`12px`), `--space-4` (`16px`), `--space-6` (`24px`), `--space-8` (`32px`).
- **Radii & Easing**: `--radius-card: 12px`, `--radius-pill: 999px`, `--ease-orbit: cubic-bezier(0.22, 1, 0.36, 1)`.

---

## 3. WebGL 3D Sun (`SunBackground.tsx`, `SunControls.tsx`, `sunPresets.ts`)

The home page (`/`) renders an interactive 3D sun via **Three.js** anchored on the left edge of the viewport, with 4 configurable presets persisted in `localStorage` (`solar_sun_config`):

| Preset | ID (`SunPresetKey`) | Core Palette (`mid` → `bright` → `hot`) | Intensity (`defaultGlow`) |
|---|---|---|---|
| **Classic Sun** | `classic` | `#D93800` → `#FF9D1C` → `#FFF6CC` | `1.0` |
| **Blue Giant** | `blueGiant` | `#0C4AB8` → `#38BDF8` → `#F0F9FF` | `1.15` |
| **Red Dwarf** | `redDwarf` | `#7F1108` → `#E11D48` → `#FDA4AF` | `0.9` |
| **Eclipse** | `eclipse` | `#090910` → `#F59E0B` → `#FFFFFF` | `1.35` |

---

## 4. WCAG 2.1 AA Compliance

- **Reinforced contrast** (`html[data-contrast='reinforced']`): upgrades borders to `2px solid var(--color-outline)` across cards, buttons, and form controls.
- **Reduced motion** (`html[data-motion='reduced']`): disables animations and transitions (`0.01ms !important`).
- **Touch targets**: `min-height: 44px` on interactive controls (`.ghost-btn`, `.filter-pill`, `.danger-btn`).
- **Semantics & Screen Readers**: `.skip-link`, `<h1>` on every view (`.sr-only` in Studio), `aria-live="polite"` announcements in `App.tsx`, and full keyboard support (`Escape`, arrow keys in menus and `tablist` controls).
