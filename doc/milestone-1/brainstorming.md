# Brainstorming — Choix Techniques, Connexions & Questions

> **Document de travail collaboratif (Lucas, Joseph, Grégoire, Jawed)**
> Objectif : Poser nos questions, débattre des pistes techniques et verrouiller nos choix avant de rédiger les 3 rapports finaux du **Milestone 1 (Plan)**.
---
## 1. 🔌 Choix des Connexions & Services (`S ≥ 5`, `A+R ≥ 10`, min. 3 OAuth2)
### Pistes initiales
- **Google Workspace** (OAuth2) : Gmail, Drive, Calendar — *Quelles Actions / REActions exactement ?*
- **Suite Microsoft** (OAuth2) : Outlook, OneDrive, Teams — *Complexité Azure App Registration / permissions ?*
### Autres pistes à explorer (compléter jusqu'à S ≥ 5)
<table header-row="true">
<tr>
<td>Service candidat</td>
<td>Auth</td>
<td>Idées d'Actions (A)</td>
<td>Idées de REActions (R)</td>
<td>Fiabilité / Remarques API</td>
</tr>
<tr>
<td>**GitHub**</td>
<td>OAuth2</td>
<td>Nouvelle PR / Issue / Push</td>
<td>Créer une Issue / Commenter</td>
<td>Webhooks natifs très fiables</td>
</tr>
<tr>
<td>**Discord**</td>
<td>OAuth2 / Bot</td>
<td>Nouveau message / Réaction</td>
<td>Envoyer un message / Embed</td>
<td>Facile à tester en démo live</td>
</tr>
<tr>
<td>**Notion**</td>
<td>OAuth2</td>
<td>Nouvelle page en base</td>
<td>Créer une page / Ajouter bloc</td>
<td>Très visuel en soutenance</td>
</tr>
<tr>
<td>**Timer / Scheduler**</td>
<td>Interne</td>
<td>Toutes les X min / Cron</td>
<td>—</td>
<td>Zéro dépendance externe (stable)</td>
</tr>
<tr>
<td>**Webhook / HTTP**</td>
<td>Interne / Clé</td>
<td>Réception requête HTTP</td>
<td>Appel HTTP sortant</td>
<td>Utile si couplé à `SEC-SSRF`</td>
</tr>
</table>
### ❓ Questions à trancher sur les services
- Quel **workflow phare à ≥ 4 REActions** voulons-nous démontrer au Final (un vrai cas d'usage qui fait gagner du temps) ?
- Quels services supportent de **vrais webhooks** vs du **polling** ?
- Est-ce que tous nos services choisis sont **100% utilisables sur Web ET Mobile** (rappel : les quotas sont calculés sur le client le moins complet) ?
---
## 2. 🧱 Questions sur la Stack Technique
### ⚙️ Back-end (Application Server)
- **Candidats envisagés** : ***Python (FastAPI)***
- **Points de débat** :
	- Génération automatique + validation stricte d'**OpenAPI v3** ?
	- Facilité pour **OIDC** (login) + **OAuth2** (délégation & refresh tokens) ?
	- Exécution des **hooks en arrière-plan** (worker séparé, cron, queue) ?
	- Qui connaît quoi dans l'équipe ?
### 🖥️ Front-end Web & 📱 Mobile Android
- **Web (Builder uniquement sur Web)** : *[Ex: React + Vite / Vue / Svelte]* — Canvas node-based (ex. React Flow) ou wizard par étapes ?
- **Mobile Android** : ***Flutter*** — Comment garantir le **build reproductible de l'APK** via Docker Compose / CI ?
- **Points communs** :
	- Comment partager les types depuis la spec **OpenAPI** ?
	- Quelles **2 langues (i18n)** choisir (ex. FR / EN) et comment structurer les fichiers de traduction ?
	- Quels outils pour valider **WCAG 2.1 AA** dès le début ?
---
## 3. 🧩 Choix des Exigences Additionnelles (`D ≥ 8`)
> Rappel : Choisir **hors de sa zone de confort** et répartir sur plusieurs domaines (`ENG`, `SEC`, `SYS`, `AI`).
- **Combinaisons possibles (exemples pour D ≥ 8)** :
	- *Ingénierie / Sécu* : `ENG-ASYNC` (3) + `SEC-AUTH` (2) + `SEC-CRYPTO` (2) + `SYS-SECRETS` (1) = **8 pts**
	- *Résilience / Ops* : `ENG-RETRY` (2) + `ENG-EXT` (2) + `SYS-OBS` (3) + `SYS-HEALTH` (1) = **8 pts**
	- *IA / Sécu* : `AI-NODE` (3) + `AI-GUARD` (2) + `SEC-SSRF` (2) + `AI-PROMPT` (1) = **8 pts**
- **Nos idées & répartition pressentie** :
	- Lucas : *[Exigence envisagée + pourquoi]*
	- Joseph : *[Exigence envisagée + pourquoi]*
	- Grégoire: *[Exigence envisagée + pourquoi]*
	- Jawed : *[Exigence envisagée + pourquoi]*
---
## 4. ❓ Questions Architecturales Individuelles (Brouillon)
- **Lucas** : *[Piste de question technique...]*
- **Joseph** : *[Piste de question technique...]*
- **Grégoire**: *[Piste de question technique...]*
- **Jawed** : *[Piste de question technique...]*
