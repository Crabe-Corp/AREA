# ⚙️ POC NestJS — Application Server (AREA Tek3)

Ce dossier contient la preuve de concept (**POC**) réalisée pour évaluer **NestJS (TypeScript)** en tant que serveur d'application pour le projet AREA (Epitech Tek3).

---

## 🎯 Hypothèses Validées par le POC

Ce POC a été conçu pour valider concrètement l'ensemble des contraintes critiques du sujet AREA et du **Milestone 1 (Plan)** :

| # | Hypothèse / Contrainte Sujet | Implémentation dans le POC | Validation & Preuve |
|---|-----------------------------|----------------------------|---------------------|
| **1** | **Spécification OpenAPI v3 & Swagger** | `@nestjs/swagger` + `SwaggerModule` configuré dans `src/main.ts` | Génération auto de `/api-docs` (Swagger UI) et `/api-docs-json` sans dérive possible entre code et spec. |
| **2** | **Découverte dynamique (`/about.json`)** | `ServiceRegistry` + `AboutController` conforme au standard AREA | Exposition de l'IP cliente (`client.host`), de l'heure UNIX (`server.current_time`), et des services avec leurs actions et réactions. |
| **3** | **Validation structurelle à la sauvegarde** | `WorkflowValidatorService` | Vérifie à l'enregistrement : unicité des nœuds, existence des services/actions, max 1 condition non-imbriquée avec 2 branches terminales sans fusion, et validité des clés. |
| **4** | **Interpolation sécurisée des variables** | `InterpolatorService` | Substitution stricte `{{ trigger.key }}` / `{{ node_X.key }}` sans **aucun** `eval()` ou appel arbitraire. Protection anti-prototype pollution (`__proto__`, `constructor`) et erreurs déterministes. |
| **5** | **Moteur d'exécution & Démo ≥ 4 REActions** | `WorkflowEngineService` | Exécution séquentielle avec contexte partagé, évaluation de condition (`equals`, `contains`, etc.) et exécution dynamique de 4 REActions chaînées (Discord, Teams, Calendar, Notion). |

---

## 🏗️ Architecture du POC

```text
poc/backend/NestJS/
├── src/
│   ├── about/                          # Service Discovery (/about.json)
│   │   ├── about.controller.ts
│   │   ├── about.service.ts
│   │   ├── about.controller.spec.ts    # Test du format /about.json
│   │   └── dto/about-response.dto.ts
│   ├── engine/                         # Moteur de workflow AREA
│   │   ├── models/workflow.model.ts    # Typage des triggers, conditions, nœuds
│   │   ├── interpolator.service.ts     # Moteur de templating sécurisé
│   │   ├── interpolator.spec.ts        # Tests anti-injections & interpolation
│   │   ├── workflow-validator.service.ts # Validation structurelle à la sauvegarde
│   │   ├── workflow-validator.spec.ts  # Tests de rejet / conformité structurelle
│   │   ├── workflow-engine.service.ts  # Exécuteur E2E linéaire & conditionnel
│   │   └── workflow-engine.spec.ts     # Test E2E ≥ 4 REActions
│   ├── services-registry/              # Registre dynamique des services supportés
│   │   ├── registry.service.ts         # Déclaration Google, GitHub, Discord, MS, Notion
│   │   └── interfaces/service-definition.interface.ts
│   ├── workflows/                      # Endpoints REST de l'API Workflows
│   │   ├── workflows.controller.ts     # POST create/validate, POST :id/execute
│   │   ├── workflows.service.ts        # Stockage & workflow de démo préchargé
│   │   └── dto/workflow.dto.ts         # Validation DTO Swagger / class-validator
│   ├── app.module.ts
│   └── main.ts                         # Bootstrap NestJS & Swagger OpenAPI v3
├── tsconfig.json
└── package.json
```

---

## 🚀 Démarrage Rapide

### 1. Installation des dépendances
```bash
npm install
```

### 2. Exécution de la suite de tests
```bash
npm test
```
*Tous les tests unitaires et d'intégration valident l'ensemble des 5 hypothèses.*

### 3. Compilation TypeScript
```bash
npm run build
```

### 4. Lancement du serveur en développement
```bash
npm start
```
Le serveur démarre sur le port `8080` (ou la variable d'environnement `$PORT`).

---

## 📡 Endpoints Clés Disponibles

- **Documentation Swagger UI** : `http://localhost:8080/api-docs`
- **Spécification OpenAPI v3 (JSON brut)** : `http://localhost:8080/api-docs-json`
- **Service Discovery (Standard AREA)** : `http://localhost:8080/about.json`
- **Lister les workflows** : `GET http://localhost:8080/api/workflows`
- **Valider / Créer un workflow** : `POST http://localhost:8080/api/workflows`
- **Déclencher l'exécution** : `POST http://localhost:8080/api/workflows/demo-workflow-4-reactions/execute`

### Exemple de déclenchement du workflow démo (≥ 4 REActions) :
```bash
curl -X POST http://localhost:8080/api/workflows/demo-workflow-4-reactions/execute \
  -H "Content-Type: application/json" \
  -d '{
    "payload": {
      "from": "lucas@epitech.eu",
      "subject": "Urgent: Revue d architecture",
      "body": "Validation du POC NestJS"
    }
  }'
```

---

## 📊 Synthèse pour le Rapport Milestone 1 (Plan)

- **Temps d'exécution des tests** : ~6-7 secondes pour l'ensemble des 12 tests automatisés.
- **Sécurité** : Aucune fonction `eval()` ou risque de RCE ; isolation des contextes par injection via `InterpolatorService`.
- **Typage** : Contrat OpenAPI v3 généré dynamiquement à partir des DTOs TypeScript décorés, éliminant tout risque de désynchronisation avec les clients Front-end (Web React / Mobile Flutter).
