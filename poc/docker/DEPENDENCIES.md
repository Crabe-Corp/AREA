# 🛡️ Inventaire des Dépendances & Sécurité (SEC-DEPS)

Ce document répertorie **l'ensemble des briques, images Docker et bibliothèques logicielles** de l'architecture AREA. 

> **Objectif Sécurité (`SEC-DEPS`)** : 
> - **Zéro tag `:latest`** : Toutes les versions d'images et de paquets sont verrouillées pour éviter l'introduction silencieuse de failles de sécurité de chaîne d'approvisionnement (*supply chain attacks*) ou de ruptures de compatibilité.
> - **Gestion du cycle de vie** : Définition des versions minimales sûres et des commandes de veille CVE / scan de vulnérabilités.
> - **Transparence d'avancement (Milestone 1)** : Distinction claire entre les stacks **actuellement testées et prouvées (POC Back-end NestJS)** et les **projections spéculatives (POCs Web et Mobile)** en cours de cadrage par leurs responsables respectifs.

---

## 🐳 1. Images de Conteneurs (Docker Compose)

Toutes les images Docker sont basées sur **Alpine Linux** afin de réduire au strict minimum l'empreinte mémoire et la surface d'attaque (moins de paquets système = moins de CVE potentielles) :

| Service | Image Docker Exacte | Statut | Rôle dans l'Architecture | Port Exposé |
|---|---|---|---|---|
| **Server** (Back-end) | `node:22.13.0-alpine3.21` | **Actif (POC)** | Serveur d'application NestJS, moteur de workflows et OpenAPI | `8080` |
| **Database** | `postgres:17.2-alpine` | **Actif (POC)** | Base relationnelle (utilisateurs, workflows, tokens OAuth2) | `5432` |
| **Cache & Queue** | `redis:7.4.2-alpine` | **Actif (POC)** | Cache des sessions et queue de workers asynchrones (BullMQ) | `6379` |
| **Web** (Front-end) | `nginx:1.27.3-alpine` | *Projeté* | Serveur Web statique pour l'interface client | `8081` *(prévu)* |
| **Android Builder** | `alpine:3.21.3` | *Projeté* | Conteneur de compilation de l'APK installable (`./builds/client.apk`) | — *(Volume)* |

---

## 📦 2. Dépendances du Serveur d'Application (NestJS / Node.js)

Ces packages sont verrouillés dans [poc/backend/NestJS/package-lock.json] :

### Dépendances de Production (`dependencies`)
| Package | Version Exacte | Utilité / Rôle Critique | Impact Sécurité |
|---|---|---|---|
| `@nestjs/core` | `11.2.11` | Cœur du framework d'application | Gestion du conteneur d'injection de dépendances |
| `@nestjs/common` | `11.2.11` | Décorateurs, exceptions HTTP et pipes | Standardisation du traitement des erreurs |
| `@nestjs/platform-express` | `11.2.11` | Couche adaptatrice HTTP Express | Moteur réseau Node.js sous-jacent |
| `@nestjs/swagger` | `11.4.8` | Spécification OpenAPI v3 & Swagger UI | Exposition du contrat d'API sans divergence code/spec |
| `swagger-ui-express` | `5.0.1` | Rendu interactif du Swagger dans `/api-docs` | Interface graphique de documentation |
| `class-validator` | `0.14.4` | Validation déclarative des données entrantes (DTOs) | Bloque les payloads malformés ou malveillants |
| `class-transformer` | `0.5.1` | Conversion des payloads JSON en instances typées | Évite les corruptions de types |
| `reflect-metadata` | `0.2.2` | Réflexion et métadonnées TypeScript | Requis pour le typage des décorateurs |
| `rxjs` | `7.8.2` | Flux réactifs asynchrones | Utilisé par les intercepteurs et filtres NestJS |

### Dépendances de Développement & Test (`devDependencies`)
| Package | Version Exacte | Utilité |
|---|---|---|
| `typescript` | `5.7.3` | Compilateur TypeScript (vérification statique des types) |
| `ts-node` | `10.9.2` | Exécution TypeScript en développement local |
| `jest` | `29.7.0` | Framework d'exécution des tests automatisés |
| `ts-jest` | `29.4.15` | Moteur d'exécution TypeScript pour Jest |
| `@nestjs/testing` | `11.2.11` | Utilitaires de test et mocks pour les modules NestJS |
| `@types/node` | `22.20.5` | Définitions de types pour l'API Node.js 22 |
| `@types/express` | `5.0.6` | Définitions de types pour Express 5 |
| `@types/jest` | `29.5.14` | Définitions de types pour Jest |

---

## 3. Projections & Estimations des Dépendances Futures (En cours de POC)

> [!NOTE]
> Les listes ci-dessous ne relèvent pour l'instant que de **spéculations d'architecture** pour préparer les POCs de Jawed (Front-end Web) et Gregwareeee (Mobile Flutter). Elles seront affinées et verrouillées dès que leurs POCs respectifs seront menés.

### A. Client Web (Frontend Estimations)
Stack candidate envisagée : **React 18/19 + Vite + TypeScript**.

| Package Candidat | Version Cible Projetée | Utilité Estimée | Rôle Sécurité / Sujet |
|---|---|---|---|
| `react` & `react-dom` | `~18.3.1` | Moteur de rendu UI par composants | Version LTS éprouvée |
| `vite` | `^6.0.0` | Bundler et serveur de développement rapide | Build optimisé sans vulnérabilités Webpack |
| `openapi-fetch` | `^0.13.0` | Client HTTP ultra-léger généré depuis OpenAPI v3 | Typage bout en bout avec le serveur NestJS |
| `i18next` & `react-i18next` | `^24.0.0` | Gestion de l'internationalisation | Exigence sujet : ≥ 2 langues (FR / EN) |
| `zustand` | `^5.0.0` | Gestion d'état global légère (auth, tokens) | Pas de boilerplate Redux lourd |
| `axe-core` | `^4.10.0` | Tests automatisés d'accessibilité | Exigence sujet : conformité WCAG 2.1 AA |

### B. Client Mobile Android (Mobile Estimations)
Stack candidate retenue : **Flutter SDK + Dart**.

| Package / Outil Candidat | Version Cible Projetée | Utilité Estimée | Rôle Sécurité / Sujet |
|---|---|---|---|
| `Flutter SDK` | `3.27.x LTS` | Framework cross-platform mobile | Build reproductible de l'APK |
| `dio` ou `http` | `^5.7.0` | Client HTTP avec gestion des interceptors | Refresh automatique des tokens OAuth2 |
| `flutter_secure_storage` | `^9.2.2` | Stockage sécurisé chiffré (Android KeyStore) | Protection des jetons JWT et OAuth locaux |
| `flutter_bloc` | `^8.1.6` | Gestion d'état prédictible | Isolation des états UI vs logique métier |
| `url_launcher` | `^6.3.1` | Ouverture du navigateur externe | Flux d'autorisation OAuth2 standard sécurisé |
| `intl` | `^0.20.1` | Support multilingue natif Flutter | Exigence sujet : ≥ 2 langues (FR / EN) |

---

## 4. Procédure de Scan & Veille des Vulnérabilités (Commandes CI/CD)

Conformément aux critères d'acceptation de **`SEC-DEPS`** (*Scan auto sur serveur+clients, blocage sur seuil de sévérité, rapport accessible*), voici les commandes intégrées au projet :

### 1. Audit des dépendances NPM (Back-end & futur Front-end)
```bash
cd poc/backend/NestJS
npm audit --audit-level=high
```
*Bloque la CI si une vulnérabilité de niveau `high` ou `critical` est détectée.*

### 2. Scan des images Docker via Trivy (ou Docker Scout)
```bash
# Scan de l'image construite du serveur
docker build -t area-server-poc:1.0.0 ./poc/backend/NestJS
trivy image --severity HIGH,CRITICAL area-server-poc:1.0.0
```

### 3. Mise à jour contrôlée des dépendances
Pour vérifier quelles versions plus récentes existent sans casser les versions verrouillées :
```bash
npm outdated
```
Toute montée de version doit être validée par la suite de tests automatisés : `npm test`.
