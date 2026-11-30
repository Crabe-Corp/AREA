# POC FastAPI — Application Server (AREA Tek3)

Ce dossier contient la preuve de concept (**POC**) réalisée pour évaluer **FastAPI (Python)** en tant que serveur d'application pour le projet **AREA (Epitech Tek3)**, en comparaison directe avec le POC NestJS ([poc/backend/NestJS](../NestJS)).

---

## Hypothèses Validées par le POC

L'ensemble des contraintes critiques du sujet AREA et de la checklist Notion (*Milestone 1 — Plan*) ont été implémentées et vérifiées par des tests automatisés :

| # | Hypothèse / Contrainte Sujet | Implémentation dans le POC | Validation & Preuve |
|---|---|---|---|
| **1** | **Spécification OpenAPI v3** | Natif via FastAPI + modèles **Pydantic v2** | Génération automatique de `/docs` (Swagger UI), `/redoc` et `/openapi.json` sans configuration supplémentaire. |
| **2** | **Découverte dynamique (`/about.json`)** | `ServiceRegistry` (`services_functions.py`) + routeur `about.py` | Exposition conforme de `client.host`, `server.current_time` et de la liste dynamique des services, actions et réactions. |
| **3** | **Validation structurelle à la sauvegarde** | `WorkflowValidator` (`workflow_validator.py`) + `POST /api/workflows` | Rejette avant sauvegarde (`400 Bad Request`) : trigger manquant, service/action inconnu, doublons d'IDs, condition imbriquée, et clés `{{ ... }}` non déclarées. |
| **4** | **Interpolation sécurisée des variables** | `Interpolator` (`interpolator.py`) | Substitution stricte `{{ scope.key }}` par regex + recherche dictionnaire. **Zéro `eval()` / `exec()`**, blocage des attributs spéciaux (`__class__`, etc.) et erreurs déterministes. |
| **5** | **Moteur de workflows & Démo ≥ 4 REActions** | `WorkflowEngine` (`workflow_engine.py`) | Dispatcher + chaîne linéaire + max 1 condition IF/ELSE avec 2 branches terminales sans fusion + démo exécutant **4 REActions** (Discord, Teams, Calendar, Notion). |

---

## Architecture du POC

```text
poc/backend/FastAPI/
├── src/
│   ├── main.py                         # Point d'entrée FastAPI & branchement des routeurs
│   ├── about/
│   │   └── about.py                    # Endpoint /about.json + schémas Pydantic
│   ├── services/
│   │   └── services_functions.py       # ServiceRegistry (catalogue des 5 services & outputs)
│   ├── engine/
│   │   ├── interpolator.py             # Templating sécurisé (anti-injection, mode strict)
│   │   ├── workflow_validator.py       # Validation structurelle à la sauvegarde
│   │   └── workflow_engine.py          # Moteur d'exécution (Dispatcher + linéaire + IF/ELSE)
│   └── workflows/
│       └── workflows.py                # Endpoints REST /api/workflows & démo préchargée
├── test/
│   ├── test_about.py                   # Test de conformité /about.json
│   ├── test_interpolator.py            # 5 tests : extraction, résolution, erreurs, anti-injections
│   ├── test_workflow_engine.py         # 4 tests : dispatcher, branche THEN (4 REActions), branche ELSE
│   └── test_workflow_validator.py      # 5 tests : validation structurelle & endpoints REST
├── requirements.txt
└── README.md
```

---

## Démarrage Rapide

### 1. Environnement virtuel & dépendances
```bash
cd poc/backend/FastAPI
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Lancer la suite de tests automatisés (`pytest`)
```bash
pytest -v
```
*Résultat observé : **15/15 tests passés en ~0.5 seconde**.*

### 3. Lancer le serveur en développement
```bash
uvicorn src.main:app --reload --port 8080
```

### Endpoints disponibles
- **Swagger UI (OpenAPI v3)** : `http://localhost:8080/docs`
- **ReDoc** : `http://localhost:8080/redoc`
- **Spec OpenAPI brute (JSON)** : `http://localhost:8080/openapi.json`
- **Service Discovery AREA** : `http://localhost:8080/about.json`
- **Workflows REST API** : `GET/POST http://localhost:8080/api/workflows`
- **Exécution du workflow démo (4 REActions)** : `POST http://localhost:8080/api/workflows/demo-workflow-4-reactions/execute`
