# Fiche POC — Choix Technologique Front-End Web (`client_web`)

| Métadonnée | Détail |
| :--- | :--- |
| **Projet** | **AREA — neuille** (*Action · REAction* — Epitech Tek3) |
| **Périmètre** | Application Web Front-End (`poc/web/` → futur service `client_web`) |
| **Candidats évalués** | **React 19 + Vite 8**, **Svelte 5 + Vite 8**, **Angular 22** |
| **Direction Artistique** | Identité **neuille** (*« Moins de tâches. Plus de temps. »*) |
| **Décision retenue** | **React 19 + TypeScript + Vite 8** |

---

## 1. Contexte et Objectifs du POC

Le client web d'**AREA** ne se limite pas à un tableau de bord statique : il constitue le point d'entrée principal permettant à l'utilisateur de connecter des services tiers via **OAuth2 / OIDC**, de composer dynamiquement des automatisations **Action → REAction** à partir du schéma exposé par `/about.json`, et de suivre l'exécution de ses routines.

Pour arrêter un choix technologique objectif lors du Milestone 1, nous avons réalisé **trois Proofs of Concept strictement iso-fonctionnels** dans `poc/web/` :
- [`poc/web/React_vite`](./React_vite) — **React 19 + TypeScript + Vite 8**
- [`poc/web/Svelte_vite`](./Svelte_vite) — **Svelte 5 (Runes) + TypeScript + Vite 8**
- [`poc/web/Angular`](./Angular) — **Angular 22 (Standalone + Signals) + TypeScript**

Chaque prototype implémente intégralement la maquette **neuille** (`Plus Jakarta Sans`, palette `#f8f6f1` / `#ebe2fa` / `#7043ca` / `#e4ecdd` / `#fbe6d5`, icônes SVG vectorielles dédiées, responsive desktop/mobile) ainsi que le même périmètre interactif :
1. **Accueil** : compteur temps réel de routines actives (`2 actives`), activation/pause par interrupteurs accessibles (`role="switch"`), encart d'activité *« Pendant ce temps... »* et centre de notifications.
2. **Routines** : filtrage par état (`Toutes`, `Actives`, `En pause`) et simulation d'exécution à chaud alimentant le journal d'événements.
3. **Explorer** : catalogue de modèles AREA filtrables par thématique (`Maison`, `Productivité`, `Tech`) et instanciables en un clic.
4. **Services** : gestion de connecteurs OAuth simulés (`Gmail`, `Google Drive`, `Maison & Lumières`, `Météo Locale`, `GitHub`, `Spotify`).
5. **Création à chaud** : modale complète permettant d'assembler et d'activer une nouvelle routine Action → Réaction.

---

## 2. Mesures Empiriques à Iso-Périmètre

Les métriques ci-dessous ont été relevées sur la même machine de développement (`Windows amd64`, `Node.js v25.2.1`, `npm 11.6.2`) après build de production complet de chacun des trois dossiers :

| Indicateur mesuré | React 19 + Vite 8 | Svelte 5 + Vite 8 | Angular 22 (CLI) |
| :--- | :---: | :---: | :---: |
| **Temps de build production** | **185 ms** (`tsc -b && vite build`) | 296 ms (`vite build`) | 4 024 ms (`ng build`) |
| **Paquets `node_modules` installés** | **24 paquets** | 40 paquets | 249 paquets |
| **Vulnérabilités `npm audit`** | **0** | 0 | 0 |
| **Fichiers sources dans `src/`** | **5 fichiers** (1 565 lignes) | **5 fichiers** (1 490 lignes) | 9 fichiers (1 581 lignes) + 7 configs CLI |
| **Bundle JS (brut / compressé)** | 240,6 kB / **73,7 kB gzip** | 71,7 kB / **25,9 kB gzip** | 202,5 kB / **55,5 kB transféré** |
| **Bundle CSS (brut / compressé)** | 10,55 kB / **2,54 kB gzip** | 10,58 kB / **2,55 kB gzip** | 10,82 kB / **2,22 kB transféré** |
| **Poids total de `dist/`** | 246,0 kB | 81,1 kB | 248,6 kB |
| **Compatibilité environnement Node** | **Native (0 warning)** | **Native (0 warning)** | Warnings `EBADENGINE` + impose TS 6.0 |

### Enseignements clés des mesures
- **Vitesse de compilation et CI/CD Docker** : le couple **React + Vite 8** compile **21,7× plus vite qu'Angular** (`185 ms` contre `4,02 s`) tout en embarquant **10× moins de dépendances npm** (`24` contre `249`). Dans une architecture conteneurisée (`docker compose up --build`), cette sobriété réduit drastiquement le temps de build de l'image `client_web` et la surface d'exposition Supply Chain.
- **Budget de performance réseau** : bien que Svelte 5 produise le bundle JS le plus compact (`25,9 kB` gzip), le bundle **React 19 (`73,7 kB` gzip)** demeure largement sous le seuil critique de `100 kB` gzip recommandé pour un *First Contentful Paint* instantané, rendant l'écart imperceptible à l'usage pour une Web App connectée.

---

## 3. Analyse Critique des Trois Technologies

### A. Angular 22 (`poc/web/Angular`) — Écarté
- **Points forts observés** : cadre très structuré (*batteries-included*), passage moderne aux composants *Standalone* sans `NgModule`, réactivité granulaire propre avec `signal()` / `computed()` et syntaxe de template `@if` / `@for` / `@switch`.
- **Pourquoi nous ne le retenons pas** :
  - **Surcharge d'outillage disproportionnée** : 249 paquets installés, 16 fichiers de configuration/squelette générés et un temps de compilation plus de 20 fois supérieur à Vite pour un résultat visuel et fonctionnel identique.
  - **Rigidité d'environnement** : couplage strict des versions majeures de Node.js LTS et de TypeScript (`EBADENGINE` constaté dès que l'environnement dévie d'une version paire).
  - **Écosystème moins fourni sur le créneau "Workflow Builder"** : moins de briques clés en main pour l'édition visuelle de graphes d'automatisation que dans l'écosystème React.

### B. Svelte 5 + Vite 8 (`poc/web/Svelte_vite`) — Écarté
- **Points forts observés** : excellente concision syntaxique grâce aux Runes (`$state`, `$derived`) et compilation sans Virtual DOM offrant le bundle le plus léger du comparatif (`25,9 kB` gzip).
- **Pourquoi nous ne le retenons pas** :
  - **Écosystème tiers plus restreint et en pleine transition** : la migration de l'écosystème communautaire entre Svelte 4 (*stores*) et Svelte 5 (*runes*) fragilise certaines bibliothèques tierces. Or, AREA nécessitera rapidement des composants avancés (graphes de workflows conditionnels, génération dynamique de formulaires depuis schémas JSON `/about.json`, primitives UI certifiées accessibles WCAG).
  - **Facteur humain et vélocité d'équipe** : Svelte est moins maîtrisé par l'ensemble des membres du groupe. Sur un projet annuel à forte intensité d'intégration (OAuth2 multi-providers, webhooks, tests E2E), retenir un langage de template `.svelte` moins familier créerait un goulot d'étranglement sur les revues de code et l'entraide inter-pôles.

### C. React 19 + TypeScript + Vite 8 (`poc/web/React_vite`) — **Retenu**
- **Adéquation fonctionnelle maximale avec les besoins futurs d'AREA** :
  - **Constructeur de routines et graphes** : accès natif à `@xyflow/react` (*React Flow*), référence industrielle pour représenter et éditer visuellement des chaînes *Trigger → Condition → REActions* si l'interface évolue au-delà de la liste linéaire.
  - **Synchronisation API et formulaires dynamiques** : intégration éprouvée avec `@tanstack/react-query` (cache de `/about.json`, rafraîchissement automatique du flux *« Pendant ce temps... »*), `react-hook-form` et `zod` pour générer et valider dynamiquement les champs propres à chaque Action/REAction.
  - **Accessibilité (exigence Epitech)** : écosystème mature de primitives *headless* conformes WAI-ARIA (`Radix UI` / `React Aria`) permettant de préserver à 100 % la Direction Artistique **neuille** sur-mesure sans sacrifier la navigation clavier ni les lecteurs d'écran.
- **Expérience développeur (DX) et homogénéité TypeScript** :
  - Contrairement aux templates propriétaires d'Angular ou de Svelte, le **TSX** reste du TypeScript pur vérifié de bout en bout par `tsc -b` en moins de `200 ms` avec Vite 8.
  - Les contrats de données (`Routine`, `ServiceIntegration`, schémas DTO d'`about.json`) se partagent sans friction avec une codebase serveur/outillage TypeScript et les tests automatisés (`Vitest` / `Playwright`).
- **Maîtrise collective de l'équipe** : technologie immédiatement opérationnelle pour l'ensemble des contributeurs, garantissant une capacité de livraison régulière et sans dette de formation dès le lancement du MVP.

---

## 4. Matrice de Décision Pondérée

Les coefficients reflètent les priorités d'un projet **AREA** sur l'ensemble de l'année (richesse fonctionnelle des connecteurs, vélocité d'équipe, rapidité CI/Docker, robustesse du typage et performances client) :

| Critère d'évaluation | Poids | React 19 + Vite 8 | Svelte 5 + Vite 8 | Angular 22 |
| :--- | :---: | :---: | :---: | :---: |
| **Écosystème métier AREA** (Workflow UI, OAuth, formulaires dynamiques, a11y) | **30 %** | **5 / 5** | 3 / 5 | 3,5 / 5 |
| **Maîtrise par l'équipe & Maintenabilité** (onboarding, revue de PR) | **25 %** | **5 / 5** | 3,5 / 5 | 3 / 5 |
| **DX, vitesse de build & légèreté CI Docker** (`185 ms`, 24 deps) | **20 %** | **5 / 5** | 4,5 / 5 | 2,5 / 5 |
| **Typage TypeScript & Structuration** (`tsc -b`, contrats API) | **15 %** | **4,5 / 5** | 4 / 5 | **5 / 5** |
| **Empreinte réseau & Performances runtime** (bundle gzip) | **10 %** | 4 / 5 | **5 / 5** | 4 / 5 |
| **Score global pondéré (/ 5)** | **100 %** | **4,83 / 5** | **3,78 / 5** | **3,45 / 5** |

---

## 5. Décision Finale et Architecture Cible

Nous retenons **React 19 + TypeScript + Vite 8** pour le développement du service **`client_web`** d'AREA.

### Garde-fous architecturaux retenus pour la suite du projet
Pour encadrer la souplesse de React et garantir une base de code exemplaire à grande échelle :
1. **Découpage modulaire par domaine (`feature-based`)** : séparation stricte entre `features/routines`, `features/services`, `features/auth`, `components/ui` (design system **neuille** tokenisé en variables CSS) et `lib/api` (client HTTP typé sur `/about.json`).
2. **Code-splitting par route (`React.lazy`)** : chargement différé des vues secondaires (`Explorer`, éditeur avancé, logs détaillés) afin de maintenir le bundle initial sous `80 kB` gzip.
3. **Conteneurisation légère (`client_web`)** : build multi-stage Docker (`node:22-alpine` pour `npm ci && npm run build`, puis serveur statique `nginx:alpine` non-root exposant le port `8081` / `3000`).

---

## 6. Reproduire l'Évaluation Localement

Depuis la racine du dépôt :

```powershell
# Lancer les 3 POCs en parallèle sur des ports distincts
npm --prefix poc/web/React_vite run dev    # -> http://localhost:5173 (Retenu)
npm --prefix poc/web/Svelte_vite run dev   # -> http://localhost:5174
npm --prefix poc/web/Angular run dev       # -> http://localhost:4200

# Vérifier les builds de production et tailles de bundles
npm --prefix poc/web/React_vite run build
npm --prefix poc/web/Svelte_vite run build
npm --prefix poc/web/Angular run build
```
