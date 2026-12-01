# Rapport Techno & POC — Back-end (Application Server)

> **Milestone 1 (Plan)** — Ce document compare les options serveur (sécurité incluse), présente la preuve pratique (POC) et justifie le choix final.
---
## 1. Besoins & Contraintes à Couvrir (Checklist Sujet)
- [x] **Spécification OpenAPI v3** : Exposition complète avec interface navigable (Swagger `/docs` & `/redoc`, JSON `/openapi.json`), couvrant toutes les routes et erreurs. Tests automatisés vérifiant la conformité spec ↔ implémentation.
- [x] **Séparation stricte** : Interdiction des frameworks full-stack englobant le rendu UI (API REST pure).
- [x] **Découverte dynamique** : Endpoint `/about.json` exposant Services, Actions et REActions (identifiants, descriptions, paramètres) via un `ServiceRegistry` dynamique sans hard-coding côté client.
- [x] **Moteur de workflows** : Chaîne linéaire, max 1 condition non imbriquée, 2 branches terminales sans fusion (`then_reactions` / `else_reactions`), démo ≥ 4 REActions (sans encoder 4 comme max structurel). Validation structurelle à la sauvegarde (`WorkflowValidator`).
- [x] **Interpolation sécurisée** : Substitution des clés `{{ trigger.key }}` / `{{ node_id.key }}` uniquement sur clés déclarées, gestion déterministe des valeurs manquantes (`InterpolationError`), **jamais d'évaluation de code utilisateur** (zéro `eval()` / `exec()`, blocage des attributs spéciaux `__class__` / `__proto__`).
- [ ] **Hooks & Authentification** : Hooks autonomes sans doublons ; auth locale + SSO **OIDC** + délégation **OAuth2** (cycle de vie & refresh tokens) — *planifié pour le Milestone 2 (MVP)*.
---
## 2. Comparatif des Alternatives (État de l'art)
<table header-row="true" header-column="true">
<tr>
<td>Critères d'Évaluation</td>
<td>Option 1 : NestJS (TypeScript)</td>
<td>**Option 2 : FastAPI (Python) — Retenu ✅**</td>
<td>Option 3 : Gin (Go)</td>
</tr>
<tr>
<td>Performance & Scalabilité</td>
<td>✅ Très bonne (Node async, workers BullMQ + Redis faciles)</td>
<td>✅ Bonne (async Python `uvicorn`/`uvloop`, workers Celery/ARQ + Redis)</td>
<td>✅ Excellente (goroutines natives, benchmarks HTTP/moteur très bas)</td>
</tr>
<tr>
<td>Sécurité & Auth OAuth2 / OIDC</td>
<td>✅ Libs matures (Passport, Arctic), Guards & Rate-limit intégrés</td>
<td>✅ Solide (Authlib / httpx-oauth, dépendances FastAPI, Pydantic v2)</td>
<td>⚠️ Plus bas niveau (`x/oauth2`, plus de code à écrire)</td>
</tr>
<tr>
<td>Contrat OpenAPI / Typage</td>
<td>✅ Génération Swagger auto via DTO (`@nestjs/swagger`), mais boilerplate de décorateurs</td>
<td>✅ **Natif via Pydantic v2** (OpenAPI v3 + Swagger/Redoc inclus sans dérive)</td>
<td>❌ Commentaires + génération manuelle (`swag init`), risque de dérive spec ↔ code</td>
</tr>
<tr>
<td>Vélocité & Courbe d'apprentissage</td>
<td>⚠️ Architecture lourde au démarrage (Modules, DI, friction TS 7 / `ts-jest`)</td>
<td>✅ **Très rapide à démarrer**, syntaxe légère, 15 tests en **0.55 s**</td>
<td>⚠️ Plus verbeux sur la gestion d'erreurs et le typage JSON</td>
</tr>
<tr>
<td>Écosystème & Maintenance</td>
<td>✅ Énorme écosystème NPM, ESLint/Jest/npm audit faciles en CI</td>
<td>✅ Très bon écosystème SDK/IA (`httpx`), Ruff/Pytest/pip-audit en CI</td>
<td>✅ Binaire simple, golangci-lint, mais moins de SDK tiers officiels</td>
</tr>
</table>
---
## 3. Protocole & Résultats du POC (Code exploratoire)
- **Hypothèse / Points critiques testés** :
	1. Génération automatique du contrat **OpenAPI v3** (Swagger UI + JSON brut).
	2. **Découverte dynamique** (`/about.json`) alimentée par un registre modulaire (`ServiceRegistry`) exposant 5 services (Google, GitHub, Discord, Microsoft, Notion).
	3. **Validation structurelle à la sauvegarde** (`POST /api/workflows`) : trigger obligatoire, services/actions/réactions connus, unicité des IDs, max 1 condition non imbriquée, vérification statique des variables `{{ scope.key }}`.
	4. **Interpolation stricte & sécurisée** : substitution récursive sans `eval()`/`exec()`, blocage des injections de code et attributs spéciaux (`__class__`, `__proto__`, `constructor`), erreur déterministe si clé absente.
	5. **Moteur d'exécution linéaire & conditionnel** : branchement IF/ELSE (2 branches terminales sans fusion) et scénario de démo enchaînant **4 REActions** (Discord + Teams + Google Calendar + Notion).
- **Branche / Dossiers Git des POCs** : branche `poc/backend` — 3 POCs réalisés à **parité fonctionnelle** :
	- `poc/backend/FastAPI` *(Python / FastAPI + Pydantic v2 + Pytest)*
	- `poc/backend/NestJS` *(TypeScript / NestJS 11 + Swagger + Jest)*
	- `poc/backend/GO` *(Go / Gin + Swaggo + benchmarks)*
- **Ce qui a été testé & observé** :
	- **FastAPI (Python)** : **15/15 tests automatisés passés en \~0.55 s** (`test_about.py`, `test_interpolator.py`, `test_workflow_engine.py`, `test_workflow_validator.py`, incluant des tests E2E HTTP de rejet `400` sur variable inconnue et d'exécution de la démo à 4 REActions). OpenAPI v3 (`/docs`, `/redoc`, `/openapi.json`) généré nativement sans aucune configuration additionnelle.
	- **NestJS (TypeScript)** : **12/12 tests Jest passés en \~6.6 s** (\~12× plus lent que Pytest). Boilerplate plus lourd (décorateurs `@ApiProperty`, DTOs, Modules) et friction d'outillage rencontrée entre TypeScript 7 et `ts-jest` (downgrade requis vers TypeScript `~5.7.3`). 
	- **Go (Gin)** : Parité fonctionnelle atteinte + benchmarks de performance (`benchmark_http_test.go`, `internal/engine/benchmark_test.go`), mais la dépendance aux annotations commentaires `swag init` confirme le risque de désynchronisation entre documentation Swagger et code réel.
---
## 4. Choix Final & Compromis (Trade-offs)
- **Stack retenue** : **FastAPI (****`>= 0.115`****, validé en ****`0.165.0`****) + Python 3 + Pydantic v2 + Uvicorn + Pytest** (avec **PostgreSQL ****`17.2-alpine`** et **Redis ****`7.4.2-alpine`** en versions verrouillées côté Docker).
- **Justification du choix** :
	1. **Contrat OpenAPI v3 natif et sans dérive** : Pydantic v2 combine validation stricte des requêtes/réponses (moteur Rust `pydantic-core`) et génération automatique d'OpenAPI v3, permettant aux clients Web et Flutter de consommer directement `/openapi.json`.
	2. **Productivité & rapidité d'itération** : code nettement plus concis et lisible que NestJS ou Go, courbe d'apprentissage immédiate pour l'équipe, et suite de tests \~12× plus rapide (`0.55 s` vs `6.6 s`).
	3. **Écosystème adapté aux besoins AREA** : excellentes bibliothèques pour les appels API (`httpx`), l'auth OAuth2/OIDC (`Authlib`), les workers asynchrones (`Celery`/`ARQ` + Redis) et d'éventuelles features IA (`AI-NODE`, `AI-GUARD`).
- **Compromis & Limites acceptées** :
	1. **Pas de partage natif de types TypeScript avec le client Web** → *Mitigation* : génération automatique des types/clients Web (`openapi-fetch`) et Mobile à partir de `/openapi.json` validé en CI.
	2. **Structure de projet moins rigide nativement que NestJS** → *Mitigation* : découpage modulaire strict déjà posé dans le POC (`src/about`, `src/services`, `src/engine`, `src/workflows`) et garde-fous CI (`pytest`, `ruff`, `pip-audit` pour `SEC-DEPS`).
	3. **Performances brutes inférieures à Go** → *Mitigation* : I/O asynchrone (`async/await` + `uvicorn`/`uvloop`) et déport des hooks et exécutions longues sur des workers asynchrones via Redis.
---
1. Benchmarks Comparatifs (Preuve Empirique)
Source : `poc/benchmark.md` — Mesures exécutées sur **AMD Ryzen 7 7800X3D 8-Core** (`windows/amd64`, Go `go1.27.4`, Node.js `v24.11.0`, Python/Uvicorn).
### A. Micro-benchmarks Back-end Go (Gin) — En mémoire
Commande : `go test -v "-bench=." -benchmem "-run=NONE" . ./internal/engine` (`poc/backend/GO/`).
<table header-row="true">
<tr>
<td>Benchmark</td>
<td>Itérations</td>
<td>Latence (ns/op)</td>
<td>Mémoire (B/op)</td>
<td>Allocations (allocs/op)</td>
</tr>
<tr>
<td>BenchmarkInterpolator_InterpolateMap</td>
<td>436 442</td>
<td>2 656 ns/op (\~2.66 µs)</td>
<td>1 120 B/op</td>
<td>31 allocs/op</td>
</tr>
<tr>
<td>BenchmarkValidator_Validate</td>
<td>222 691</td>
<td>5 553 ns/op (\~5.55 µs)</td>
<td>2 397 B/op</td>
<td>62 allocs/op</td>
</tr>
<tr>
<td>BenchmarkEngine_Execute4Reactions</td>
<td>59 800</td>
<td>21 073 ns/op (\~21.1 µs)</td>
<td>11 866 B/op</td>
<td>243 allocs/op</td>
</tr>
<tr>
<td>BenchmarkHTTP_About (GET /about.json)</td>
<td>127 672</td>
<td>21 382 ns/op (\~21.4 µs)</td>
<td>9 786 B/op</td>
<td>44 allocs/op</td>
</tr>
<tr>
<td>BenchmarkHTTP_ExecuteDemoWorkflow (POST /execute, 4 REActions)</td>
<td>14 487</td>
<td>84 849 ns/op (\~84.8 µs)</td>
<td>28 993 B/op</td>
<td>370 allocs/op</td>
</tr>
</table>
- L'exécution HTTP complète en mémoire d'un workflow conditionnel à 4 REActions (binding JSON + validation structurelle + interpolation `{{ scope.key }}` + évaluation de condition) prend **\~85 µs** (`11/11` tests passés).
### B. Benchmark HTTP Cross-Langage (Go vs NestJS vs FastAPI)
Benchmark HTTP live en loopback (`127.0.0.1`, 30 requêtes de warmup, `0` erreur sur l'ensemble des runs) : **Go (Gin)** binaire compilé (`area-poc-go.exe`), **NestJS (Express)** compilé (`node dist/main.js`), **FastAPI (Uvicorn)** (`uvicorn src.main:app --log-level warning`).
**Séquentiel (\`concurrency = 1\`, \`1 000\` requêtes) :**
<table header-row="true">
<tr>
<td>Backend</td>
<td>Endpoint</td>
<td>Débit</td>
<td>Moyenne</td>
<td>p50</td>
<td>p95</td>
<td>p99</td>
</tr>
<tr>
<td>Go (Gin)</td>
<td>GET /about.json</td>
<td>909.8 req/s</td>
<td>1.10 ms</td>
<td>0.53 ms</td>
<td>3.61 ms</td>
<td>10.91 ms</td>
</tr>
<tr>
<td>NestJS (Express)</td>
<td>GET /about.json</td>
<td>3 166.4 req/s</td>
<td>0.32 ms</td>
<td>0.00 ms</td>
<td>1.00 ms</td>
<td>2.30 ms</td>
</tr>
<tr>
<td>FastAPI (Uvicorn)</td>
<td>GET /about.json</td>
<td>919.1 req/s</td>
<td>1.09 ms</td>
<td>0.74 ms</td>
<td>2.21 ms</td>
<td>5.08 ms</td>
</tr>
<tr>
<td>Go (Gin)</td>
<td>POST .../execute (4 REActions)</td>
<td>1 105.0 req/s</td>
<td>0.90 ms</td>
<td>0.53 ms</td>
<td>2.98 ms</td>
<td>6.82 ms</td>
</tr>
<tr>
<td>NestJS (Express)</td>
<td>POST .../execute (4 REActions)</td>
<td>1 339.9 req/s</td>
<td>0.75 ms</td>
<td>0.51 ms</td>
<td>2.52 ms</td>
<td>5.54 ms</td>
</tr>
<tr>
<td>FastAPI (Uvicorn)</td>
<td>POST .../execute (4 REActions)</td>
<td>727.6 req/s</td>
<td>1.37 ms</td>
<td>0.89 ms</td>
<td>4.52 ms</td>
<td>9.03 ms</td>
</tr>
</table>
**Concurrent (\`concurrency = 32\`, \`2 000\` requêtes) :**
<table header-row="true">
<tr>
<td>Backend</td>
<td>Endpoint</td>
<td>Débit</td>
<td>Moyenne</td>
<td>p50</td>
<td>p95</td>
<td>p99</td>
</tr>
<tr>
<td>Go (Gin)</td>
<td>GET /about.json</td>
<td>1 780.0 req/s</td>
<td>17.79 ms</td>
<td>16.12 ms</td>
<td>36.20 ms</td>
<td>58.61 ms</td>
</tr>
<tr>
<td>NestJS (Express)</td>
<td>GET /about.json</td>
<td>5 030.4 req/s</td>
<td>6.26 ms</td>
<td>5.10 ms</td>
<td>12.44 ms</td>
<td>28.47 ms</td>
</tr>
<tr>
<td>FastAPI (Uvicorn)</td>
<td>GET /about.json</td>
<td>865.2 req/s</td>
<td>36.85 ms</td>
<td>23.67 ms</td>
<td>148.96 ms</td>
<td>319.53 ms</td>
</tr>
<tr>
<td>Go (Gin)</td>
<td>POST .../execute (4 REActions)</td>
<td>4 556.6 req/s</td>
<td>6.98 ms</td>
<td>5.43 ms</td>
<td>15.96 ms</td>
<td>24.37 ms</td>
</tr>
<tr>
<td>NestJS (Express)</td>
<td>POST .../execute (4 REActions)</td>
<td>2 701.3 req/s</td>
<td>11.74 ms</td>
<td>10.64 ms</td>
<td>23.22 ms</td>
<td>38.73 ms</td>
</tr>
<tr>
<td>FastAPI (Uvicorn)</td>
<td>POST .../execute (4 REActions)</td>
<td>1 873.1 req/s</td>
<td>17.02 ms</td>
<td>16.46 ms</td>
<td>22.63 ms</td>
<td>26.15 ms</td>
</tr>
</table>
- **Exécution concurrente de workflows (\`POST .../execute\`)** : **Go (Gin)** domine à **4 556.6 req/s** (**\~1.7×** NestJS et **\~2.4×** FastAPI) avec les latences p50/p95/p99 les plus basses — ce qui confirme le compromis n°3 de la section 4, tout en gardant FastAPI largement suffisant (`1 873.1 req/s`, p99 `26.15 ms`) grâce à l'I/O asynchrone et aux workers Redis.
- **Note sur \`GET /about.json\`** : Go utilisait `gin.Default()` (avec le middleware synchrone `gin.Logger()` actif sur stdout à chaque requête), alors que NestJS et FastAPI tournaient sans log stdout par requête.
- **Suites de tests** : Go (`11/11`), NestJS (`12/12`), FastAPI (`15/15`).
