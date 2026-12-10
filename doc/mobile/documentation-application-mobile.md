# Documentation Technique - Client Mobile AREA (Flutter)

> **État actuel** : application mobile fonctionnelle sur émulateur et appareil Android, connectée aux endpoints opérationnels du backend FastAPI, avec séparation stricte entre **Mode Réel** et **Mode Démo** (données mockées).

---

## 1. Vue d'ensemble & Architecture

L'application suit une architecture légère en 3 couches sous `mobile/lib/` :

1. **Présentation (`screens/`, `widgets/`, `theme/`, `l10n/`)** : écrans Material 3, barre flottante à 5 onglets (`MainShell`), thème dynamique `SolarTheme` (8 planètes × Clair/Sombre), traductions `AppStrings` (FR/EN).
2. **État applicatif (`app.dart`)** : `AreaAppState` (`ChangeNotifier`) exposé via `AreaAppScope` (`InheritedNotifier`).
3. **Données & Réseau (`models/api_models.dart`, `services/area_api_client.dart`)** : client HTTP typé sur le contrat OpenAPI v3 avec renouvellement JWT automatique sur `401`.

Schémas associés :
- [Architecture applicative (draw.io)](schemas/mobile-architecture.drawio) · [Aperçu PNG](schemas/mobile-architecture.drawio.png)
- [Parcours utilisateur & navigation (draw.io)](schemas/mobile-navigation-flow.drawio) · [Aperçu PNG](schemas/mobile-navigation-flow.drawio.png)

![Architecture Mobile Flutter](schemas/mobile-architecture.drawio.png)

![Parcours Utilisateur Mobile](schemas/mobile-navigation-flow.drawio.png)

### Séparation stricte Mode Réel vs Mode Démo
- **Par défaut (`isDemoMode = false`)** : l'application n'affiche **aucune donnée mockée**. Si un endpoint backend renvoie `501 Not Implemented`, l'écran concerné affiche explicitement l'état non implémenté (ou le catalogue `/about.json` disponible).
- **Mode Démo explicite (`isDemoMode = true`)** : accessible depuis le bouton **Mode démo (données mockées)** sur `ServerConfigScreen`, permettant de prévisualiser l'ensemble des écrans avec `DemoFixtures` sans dépendre du serveur.

---

## 2. Parcours & Écrans implémentés

| Écran | Fichier | Rôle |
|---|---|---|
| Configuration serveur | `mobile/lib/screens/server_config_screen.dart` | Saisie dynamique de l'URL serveur (`http://10.0.2.2:8080` sur émulateur), test `/health` + `/about.json`, accès au Mode Démo. |
| Connexion | `mobile/lib/screens/login_screen.dart` | Authentification email/mot de passe, gestion `429 Retry-After` (compte à rebours), boutons OIDC GitHub / Google (logos vectoriels). |
| Inscription | `mobile/lib/screens/register_screen.dart` | Création de compte, choix de la langue (`fr`/`en`), dialog de validation email acceptant token ou lien complet (Mailpit). |
| Shell principal | `mobile/lib/screens/main_shell.dart` | Navigation flottante à 5 onglets : Accueil, Workflows, Services, Activité, Réglages + accès Notifications. |
| Accueil | `mobile/lib/screens/home_screen.dart` | Synthèse des exécutions, 2 workflows épinglés, 2 exécutions récentes, *pull-to-refresh* (`syncWithBackend`). |
| Workflows | `mobile/lib/screens/workflows_screen.dart` | Recherche, filtres (Tous / Actifs / En pause), regroupement par service déclencheur, toggle actif/inactif. |
| Détail workflow | `mobile/lib/screens/workflow_detail_screen.dart` | Chaîne Trigger → Condition → Réactions (lecture seule), stats d'exécution, boutons **Tester (`dry-run`)** et **Exécuter (`execute`)**. |
| Trace d'exécution | `mobile/lib/screens/execution_log_screen.dart` | Payload JSON du trigger, statut par étape, durée et message d'erreur détaillé. |
| Services | `mobile/lib/screens/services_screen.dart` | Liste dynamique des services récupérés depuis `/about.json` (et `/api/v1/services` dès qu'implémenté côté back), avec bandeau d'état HTTP `501` si OAuth2 est en attente. |
| Détail service | `mobile/lib/screens/service_detail_screen.dart` | Actions et réactions découvertes dynamiquement + gestion OAuth2 (`/authorize`, `DELETE`). |
| Activité & Notifications | `mobile/lib/screens/activity_screen.dart`, `notifications_screen.dart` | Historique agrégé des exécutions (`GET /api/v1/workflows/{id}/logs`) avec filtres par statut. |
| Réglages | `mobile/lib/screens/settings_screen.dart` | Profil utilisateur (`GET /api/v1/auth/me`), sélecteur des 8 thèmes planétaires, mode clair/sombre, langue FR/EN, URL serveur, déconnexion. |

---

## 3. Intégration Backend (Contrat OpenAPI v3)

### Endpoints branchés et fonctionnels
- `GET /health` et `GET /about.json` : diagnostic serveur + découverte dynamique des services, actions et réactions (aucun nom de service n'est codé en dur).
- `POST /api/v1/auth/register`, `POST /api/v1/auth/verify`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh` (automatique sur `401`), `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`.
- `GET /api/v1/workflows`, `POST /api/v1/workflows/{id}/toggle`, `POST /api/v1/workflows/{id}/dry-run`, `POST /api/v1/workflows/{id}/execute`, `GET /api/v1/workflows/{id}/logs`.

### Endpoints prêts côté client mais retournant `501 Not Implemented` côté backend
- `GET /api/v1/auth/oidc/{provider}` (SSO GitHub / Google).
- `GET /api/v1/services`, `GET /api/v1/services/{service}/authorize`, `DELETE /api/v1/services/{service}` (connexion OAuth2 par utilisateur - en attendant, le catalogue réel des services reste visible via `/about.json`).

### Endpoints exclusivement serveur (non appelés par le mobile)
- `GET /api/v1/services/{service}/callback` : redirection OAuth2 appelée par le fournisseur externe dans le navigateur.
- `POST /api/v1/webhooks/github/{hook_id}` : webhook entrant appelé par GitHub.

---

## 4. Identité Visuelle, Accessibilité & i18n

Toutes les propositions de charte graphique explorées sur Figma ainsi que la charte finale implémentée sont archivées en PDF dans `doc/mobile/brand/` :

- Propositions exploratoires (Figma) :
  - [`corporate_identity_mercury.pdf`](brand/corporate_identity_mercury.pdf)
  - [`corporate_identity_gizeh.pdf`](brand/corporate_identity_gizeh.pdf)
  - [`corporate_identity_vinland.pdf`](brand/corporate_identity_vinland.pdf)
- Directions SOLAR (Figma) :
  - [`corporate_identity_solar_orbites.pdf`](brand/corporate_identity_solar_orbites.pdf)
  - [`corporate_identity_solar_strates.pdf`](brand/corporate_identity_solar_strates.pdf)
  - [`corporate_identity_solar_eclipse.pdf`](brand/corporate_identity_solar_eclipse.pdf)
- Charte finale retenue (code Flutter, non présente sur Figma) :
  - [`corporate_identity_solar_final.pdf`](brand/corporate_identity_solar_final.pdf) - base bleue `#234B89` / `#A8C8FF` + **8 thèmes planétaires** (`Mercure`, `Vénus`, `Terre`, `Mars`, `Jupiter`, `Saturne`, `Uranus`, `Neptune`) en mode clair et sombre.

---

## 5. Build, CI/CD & Tests

- **SDK & Build Android** : aligné avec l'image Docker CI `ghcr.io/cirruslabs/flutter:3.29.3` (`mobile/Dockerfile`), Gradle `8.10.2`, AGP `8.7.3`, Kotlin `2.0.21` et JDK `21`.
- **Qualité & Tests** :
  ```bash
  cd mobile
  dart format --output=none --set-exit-if-changed .
  flutter analyze
  flutter test
  ```
  - `7/7` tests widget/unitaires dans `mobile/test/area_mobile_test.dart` (parcours serveur → login → mode démo, navigation 5 onglets, cibles tactiles ≥ 48 dp, rate-limit `429`, switch FR/EN, 8 thèmes planétaires, regroupement par service).
