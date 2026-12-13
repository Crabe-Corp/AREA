# Charte Graphique & Identité Visuelle — Solar Web

> **Direction Artistique : Solar** — Interface minimaliste à haut contraste pensée pour l'automatisation visuelle, alignée sur les mêmes tokens fondamentaux que le client mobile et enrichie d'un fond solaire WebGL interactif sur l'accueil.

---

## 1. Palette de couleurs (`frontend/src/web/src/styles/tokens.css`)

### Mode Sombre (défaut) & Mode Clair

| Rôle sémantique | Token CSS | Mode Sombre (`[data-theme='dark']`) | Mode Clair (`[data-theme='light']`) |
|---|---|---|---|
| **Primaire (Accent)** | `--color-primary` | `#A8C8FF` | `#234B89` |
| **Texte sur Primaire** | `--color-on-primary` | `#101824` | `#FFFFFF` |
| **Conteneur Primaire** | `--color-primary-container` | `#273C59` | `#E3ECFA` |
| **Arrière-plan** | `--color-bg` | `#101824` | `#F4F7FC` |
| **Surface (Cartes / Panneaux)** | `--color-surface` | `#1B2738` | `#FFFFFF` |
| **Texte principal** | `--color-on-surface` | `#EDF3FC` | `#172338` |
| **Texte secondaire** | `--color-secondary-text` | `#B8C7D9` | `#4C5B70` |
| **Bordure / Contour** | `--color-outline` | `#8798B0` | `#6D7B8E` |

### Palette de statuts adaptée aux daltoniens (`StatusBadge.tsx`)

Aucun statut ne repose uniquement sur la couleur : chaque badge associe **icône SVG dédiée + texte explicite + contraste WCAG AA**.

| État | Token | Sombre | Clair |
|---|---|---|---|
| **Succès (`success`)** | `--color-success` | `#83CAE3` | `#205C78` |
| **Erreur (`failed`)** | `--color-error` | `#E0ADEB` | `#773D82` |
| **En cours (`running`)** | `--color-running` | `#F2CE84` | `#795200` |

---

## 2. Typographie, Espacements & Mouvement

- **Famille typographique** (`--font-sans`) : `'Roboto', Arial, system-ui, -apple-system, sans-serif`.
- **Échelle de texte accessible** : pilotée via `html[data-font-scale]` (`100 %` = `15px`, `115 %` = `17.25px`, `130 %` = `19.5px`) sans `zoom` CSS afin de préserver l'alignement des coordonnées React Flow.
- **Échelle d'espacements** : `--space-1` (`4px`), `--space-2` (`8px`), `--space-3` (`12px`), `--space-4` (`16px`), `--space-6` (`24px`), `--space-8` (`32px`).
- **Rayons & Courbes** : `--radius-card: 12px`, `--radius-pill: 999px`, `--ease-orbit: cubic-bezier(0.22, 1, 0.36, 1)`.

---

## 3. Soleil 3D WebGL (`SunBackground.tsx`, `SunControls.tsx`, `sunPresets.ts`)

La page d'accueil (`/`) intègre un soleil 3D interactif rendu via **Three.js** sur le bord gauche de l'écran, avec 4 presets configurables et persistés en `localStorage` (`solar_sun_config`) :

| Preset | ID (`SunPresetKey`) | Teinte principale (`mid` → `bright` → `hot`) | Intensité (`defaultGlow`) |
|---|---|---|---|
| **Soleil Classique** | `classic` | `#D93800` → `#FF9D1C` → `#FFF6CC` | `1.0` |
| **Géante Bleue** | `blueGiant` | `#0C4AB8` → `#38BDF8` → `#F0F9FF` | `1.15` |
| **Naine Rouge** | `redDwarf` | `#7F1108` → `#E11D48` → `#FDA4AF` | `0.9` |
| **Éclipse** | `eclipse` | `#090910` → `#F59E0B` → `#FFFFFF` | `1.35` |

---

## 4. Conformité Accessibilité (WCAG 2.1 AA)

- **Contraste renforcé** (`html[data-contrast='reinforced']`) : bordures portées à `2px solid var(--color-outline)` sur toutes les cartes, boutons et champs de formulaire.
- **Mouvement réduit** (`html[data-motion='reduced']`) : désactivation des animations et transitions (`0.01ms !important`).
- **Cibles tactiles** : `min-height: 44px` sur les boutons d'action (`.ghost-btn`, `.filter-pill`, `.danger-btn`).
- **Sémantique & Lecteurs d'écran** : lien d'évitement `.skip-link`, `<h1>` présent sur toutes les vues (`.sr-only` dans le Studio), région `aria-live="polite"` dans `App.tsx`, navigation clavier complète (`Escape`, flèches dans les menus et `tablist`).
