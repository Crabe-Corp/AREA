# AREA — Hub Projet (Epitech Tek3)

> **Projet** : Suite logicielle d'automatisation (style IFTTT / Zapier) composée d'un **Application Server**, d'un **Client Web** et d'un **Client Mobile Android**.
> **Équipe (M = 4)** : **Lucas**, **Joseph**, **Grégoire**, **Jawed**
---
## 🎯 Quotas Officiels du Sujet (M = 4)
<table header-row="true">
<tr>
<td>Indicateur</td>
<td>Formule</td>
<td>Objectif Minimum</td>
<td>Notes</td>
</tr>
<tr>
<td>**Services (S)**</td>
<td>`S ≥ 1 + M`</td>
<td>**≥ 5 services**</td>
<td>Au moins **3** avec délégation **OAuth2**</td>
</tr>
<tr>
<td>**Actions + REActions**</td>
<td>`A + R ≥ 2 × M + 2`</td>
<td>**≥ 10**</td>
<td>Calculé sur le **client le moins complet** (Web vs Mobile)</td>
</tr>
<tr>
<td>**Catalogue (D)**</td>
<td>`D ≥ 2 × M`</td>
<td>**≥ 8 points**</td>
<td>Hors zone de confort, multi-domaines (`ENG`, `SEC`, `SYS`, `AI`)</td>
</tr>
</table>
> ⚠️ **Règle d'or** : *Quality \>\> Quantity*. Une feature non terminée ou non démontrable en live compte **0**. Chaque membre doit pouvoir défendre une **décision architecturale** individuelle lors de la soutenance finale.
---
## 🗓️ Les 3 Jalons (Milestones)
- **Milestone 1 — Plan (J+7)** : 3 rapports Techno & POC (Front, Back, Persistance), sélection catalogue (`D ≥ 8`), question architecturale individuelle par membre, découpage des tâches, méthode & outils.
- **Milestone 2 — Minimum Viable Product (S+4)** : Déploiement Docker Compose + APK Android, 1 workflow end-to-end (1 Trigger + ≥ 2 REActions + 1 Condition), 1ère doc technique, ≥ 1/3 des points catalogue observables, CI/CD (linter + tests + build), OpenAPI v3 servie.
- **Milestone 3 — Final Product** : Produit complet, workflow démo ≥ 4 REActions, audit WCAG 2.1 AA, i18n (≥ 2 langues), `README.md` + `HOWTOCONTRIBUTE.md`, preuves `SEC-*`, post-mortem, défense individuelle.
---
## 🛠️ Méthode de Gestion, Outils & Conventions
- **Méthodologie — Scrumban (Scrum + Kanban) : **1 sprint de 1 semaine, 1 sprint de 3 semaines et un sprint de 4 semaines sur les 8 semaines de projet (23/11/2026 → 17/01/2027), alignés sur les 3 jalons/défenses (Plan S1 → défense 01/12 ; MVP S2–S4 → défense 18/12 ; Final S5–S8 → rendu 17/01 & défense 18/01) avec pilotage continu en Kanban (À faire → En cours → En review → Fait). Rituels : sprint planning chaque lundi de début de sprint (priorisation, assignation, dépendances), points synchro mercredi/vendredi sur Discord, et rétrospective après chaque défense.
- **Outils de suivi & communication : **Notion (source de vérité unique : ce Hub, rapports techno/ADRs, backlog ordonnancé avec sprints/échéances/dépendances, suivi des services et fiches individuelles) + GitHub Crabe-Corp/AREA (code source, Pull Requests liées aux IDs du backlog, GitHub Actions) + Discord (communication synchrone par pôles et alertes CI).
- **Convention Git : **branches protégées main (stable/démo) et dev (intégration) ; branches de travail préfixées feat/, fix/, poc/, docs/ ; Conventional Commits (feat:, fix:, refactor:, docs:, test:, ci:) ; Pull Request vers dev avec review obligatoire d'au moins 1 pair et CI verte avant merge.
- **CI/CD (GitHub Actions) : **à chaque PR/push : exécution automatique des linters (ruff Python, eslint Web, dart analyze Flutter), tests unitaires & API (pytest, tests clients), validation du contrat OpenAPI v3, scan de secrets & dépendances (SEC-DEPS / SYS-SECRETS), puis build Docker Compose & APK Android.
---
## 📂 Navigation de l'Espace
Les bases de données et sous-pages ci-dessous regroupent toute la préparation du **Milestone 1 (Plan)**, du **MVP** et du **Final**.
### 🗄️ Bases de Données (Suivi & Quotas)
<callout icon="💡">
	📋 **Kanban actif** : [Kanban - Additional Features (D ≥ 8)](https://app.notion.com/p/423e09474cd7816581ccc26a4862942f) *et *[Catalogue détaillé & critère](/p/423e09474cd781798b9de417221392d1?pvs=25)
</callout>
<database url="https://app.notion.com/p/421e09474cd7815195c1ce747d484721" inline="false" data-source-url="collection://421e0947-4cd7-8148-8830-000b9c9bd52c">🔌 Services, Actions & REActions (S ≥ 5, A+R ≥ 10)</database>
<database url="https://app.notion.com/p/421e09474cd781d8bd91ed3f809238c0" inline="false" data-source-url="collection://421e0947-4cd7-8113-b139-000b002874f4">👥 Équipe & Défense Individuelle</database>
<database url="https://app.notion.com/p/421e09474cd781079894c71fd85d697f" inline="false" data-source-url="collection://421e0947-4cd7-8172-8bad-000b4cfda974">✅ Backlog & Tâches (Plan / MVP / Final)</database>
---
### 📁 Dossiers & Documentation
**Milestone 3 — Final Product & Soutenance**
**Milestone 2 — Minimum Viable Product (S+4)**
**Milestone 1 - Plan (J+7)**
---
### 📎 Sujets Officiels
- `area-project.pdf`
- `area-additional_features.pdf`
- `area-security_evidence.pdf`
mvp=creer_une_area_de_bout_en_bout+docker_qui_lance_web_et_mobile+1_action_1_reaction
