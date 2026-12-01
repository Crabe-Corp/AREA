# Architecture & Décisions Techniques (Common Base)

> Liste des grands chantiers d'architecture à trancher, documenter et défendre devant le jury.
---
## 1. Décisions Clés de la Base Commune
### 🐳 Architecture Conteneurs (Docker Compose)
- Découpage des services (Application Server, Web Client, DB, Worker/Redis si applicable, Builder Android APK).
- Ports exposés en local, variables d'environnement (`.env.example`), commande de build/démarrage reproductible.
- Production de l'APK Android installable.
### 📜 Contrat d'API & Service Discovery
- Format du endpoint de découverte (`/about.json` ou équivalent) exposant Services, Actions, REActions et paramètres.
- Validation automatisée OpenAPI v3 ↔ implémentation (tests CI bloquants en cas de dérive).
### 🔐 Sécurité & Authentification (OIDC vs OAuth2)
- **OIDC** (*qui est l'utilisateur*) : liaison d'une identité externe avec un compte local.
- **OAuth2** (*ce que l'app est autorisée à faire*) : cycle de vie des credentials délégués pour les hooks autonomes (stockage, refresh, révocation).
### ⚙️ Sémantique des Workflows & Hooks
- Validation structurelle à la sauvegarde (branches vides autorisées ou non ?, clés publiées déclarées).
- Gestion déterministe des valeurs manquantes au runtime lors de la substitution `{{ node.key }}`.
- Stratégie de détection des Actions (polling planifié vs webhooks) et mécanisme de **déduplication** des événements.
---
## 2. Modèle d'ADR (Architecture Decision Record)
> À dupliquer pour chaque décision majeure (obligatoire si `ENG-ADR` est sélectionné).
### ADR-00X : [Titre de la décision]
- **Date** : YYYY-MM-DD \| **Statut** : Proposé / Accepté / Remplacé par ADR-00Y
- **Auteur(s)** : [Membre(s)]
- **Contexte** : Quel problème technique devons-nous résoudre et quelles sont les contraintes ?
- **Alternatives envisagées** :
	1. Option A (rejetée pour ce projet car...)
	2. Option B (rejetée pour ce projet car...)
	3. Option C (retenue)
- **Décision** : Ce que nous choisissons et pourquoi.
- **Conséquences & Compromis** : Impacts positifs, coûts acceptés, risques résiduels.
---
## 💡 Bonnes Pratiques & Pistes d'Architecture (Notes de l'équipe)
- Scalabilité & Infra : Scale des ressources selon le nombre d'utilisateurs (Docker & Kubernetes → SYS-K8S) + Cache base de données.
- Sécurité & Auth : Connexions Google, GitHub, Microsoft + système local ; 2FA, Rôles et Rate limiting (→ SEC-AUTH).
- Contrat API : Mêmes appels API documentés (OpenAPI) pour le Front-end Web (Jawed) et le Mobile Flutter (Grégoire).
- Qualité & CI/CD : Coding style checker, alertes de mise à jour des dépendances/outils dans la CI (→ SEC-DEPS), et développement guidé par les tests (erreurs, rôles, API).
- Observabilité & Logs : Logs des actions critiques + debug/erreurs globales, système de notification, rétention des logs 1 an (→ SYS-OBS).
- Documentation : Documenter étape par étape et schématiser les piliers de fonctionnement d'AREA.
<embed src="https://viewer.diagrams.net/?border=0&tags=%7B%7D&lightbox=1&highlight=0000ff&edit=_blank&layers=1&nav=1&title=AREA.drawio&dark=auto#Uhttps%3A%2F%2Fdrive.google.com%2Fuc%3Fid%3D1S4Z7WHvy73koew8t7K8Xvkwi6pzDSXk-%26export%3Ddownload"></embed>
