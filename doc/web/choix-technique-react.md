# Choix Technique Web - React 19 + Vite 8 vs Svelte 5 vs Angular 22

> **Pôle Web (AREA)** — Synthèse issue de la fiche PoC [`poc/web/Technical_choice.md`](../../poc/web/Technical_choice.md) et des choix d'architecture retenus pour le client Web de production (`frontend/src/web/`).

---

## 1. Exigences et contraintes du sujet

- **Workflow Builder visuel dédié au Web** : contrairement au client mobile, le client Web embarque l'éditeur nodal complet (Trigger, Condition **IF/ELSE**, REActions chaînées, interpolation `{{ trigger.* }}`, test `dry-run` et diagnostic pré-vol).
- **Découverte dynamique & contrat OpenAPI v3** : découverte des services via `GET /about.json`, authentification JWT + OIDC, gestion des abonnements OAuth2 / clés API (`MVP-09`), et suivi temps réel des exécutions (`MVP-10` / `MVP-11`).
- **Accessibilité (WCAG 2.1 AA)** : navigation clavier complète, hiérarchie sémantique ARIA (`tablist`, `menu`, `alert`, `aria-live="polite"`), cibles tactiles `>= 44px`, contrastes AA adaptés aux daltoniens, échelle typographique sans `zoom` CSS.
- **Internationalisation (i18n)** : interface bilingue **FR / EN** pilotée à 100 % par des dictionnaires JSON typés (`fr.json`, `en.json`).

---

## 2. Comparatif des 3 options (Mesures PoC dans `poc/web/`)

Les métriques ci-dessous proviennent des trois PoCs iso-fonctionnels réalisés dans `poc/web/` (`React_vite`, `Svelte_vite`, `Angular`) :

| Critère | Option 1 : React 19 + TypeScript + Vite 8 | Option 2 : Svelte 5 + Vite 8 | Option 3 : Angular 22 (CLI) |
|---|---|---|---|
| **Build de production (PoC)** | **185 ms** (`tsc -b && vite build`) | 296 ms (`vite build`) | 4 024 ms (`ng build`) |
| **Dépendances `node_modules` (PoC)** | **24 paquets** | 40 paquets | 249 paquets |
| **Bundle JS (gzip)** | 73,7 kB | **25,9 kB** | 55,5 kB |
| **Éditeur nodal (Workflow Builder)** | **`@xyflow/react` (React Flow)** : référence industrielle pour les graphes conditionnels | Écosystème en migration Svelte 4 → 5, moins fourni | Moins de briques clés en main prêtes pour React Flow |
| **Typage & DX** | TSX vérifié de bout en bout par `tsc` + `eslint --max-warnings 0` | Templates `.svelte` propriétaires | Couplage strict Node/TypeScript (`EBADENGINE`) |
| **Rendu 3D & Accessibilité** | `three` (WebGL) + primitives ARIA sur-mesure | Possible mais adoption équipe moindre | Plus lourd à bundler en conteneur Docker |

---

## 3. Choix final retenu : React 19 + TypeScript + Vite 8

### Justifications principales

1. **Adéquation maximale avec le Workflow Builder (`@xyflow/react` v13)** : React Flow offre nativement les nœuds personnalisés (`FlowNodes.tsx`), les arêtes conditionnelles **THEN / ELSE**, le zoom/panning, le redimensionnement et le menu contextuel nécessaires à l'éditeur MVP-18.
2. **Sobriété CI/CD et rapidité de build Docker** : `tsc -b && vite build` compile le client de production en moins d'une seconde dans l'image `node:22.13.0-alpine3.21` avant de servir les assets statiques via `nginx:1.27.3-alpine`.
3. **Typage strict du contrat OpenAPI** : les schémas Pydantic v2 du backend (`WorkflowResponse`, `ServiceConnectionStatus`, `ExecutionLogResponse`, `HookResponse`) sont reflétés à l'identique dans `src/types/api.ts`, avec vérification statique `tsc --noEmit` et tests unitaires `Vitest`.
4. **Rendu 3D & Design System maîtrisé** : intégration directe de `three` (`SunBackground.tsx`) sans surcouche lourde, couplée à un système de tokens CSS (`tokens.css`) sans framework CSS bloquant pour l'accessibilité WCAG 2.1 AA.
5. **Maîtrise collective de l'équipe** : stack immédiatement opérationnelle pour les revues de code, la maintenance et l'intégration continue.

### Compromis acceptés et alternatives écartées

- **Compromis acceptés** : gestion explicite du bundle (lazy loading `React.lazy` sur chaque vue + chunking de `@xyflow/react` et `three`), et écriture de la couche client HTTP typée sans dépendance lourde de runtime.
- **Alternatives écartées** :
  - **Angular 22** : surcharge d'outillage (`249` paquets, build `21,7×` plus lent sur le PoC) disproportionnée pour un microservice `client_web`.
  - **Svelte 5** : bundle très léger mais écosystème tiers en transition et maîtrise moindre dans l'équipe.
