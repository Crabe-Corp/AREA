# Choix Technique Mobile — Flutter vs Kotlin vs React Native

> **Pôle Mobile (AREA)** — Synthèse issue du Hub Notion (*Rapport Techno & POC - Front-end*, *Architecture & Décisions Techniques*) et du PoC réalisé dans `poc/mobile/`.

---

## 1. Exigences et contraintes du sujet

- **Client Mobile Android** : configuration dynamique de l’URL du serveur (`ServerConfigScreen`), consultation et activation/désactivation des workflows (**le builder visuel de workflows est exclu du mobile et réservé au Web**).
- **Séparation stricte** : client découplé communiquant avec le serveur FastAPI via le même contrat OpenAPI v3 que le client Web.
- **Accessibilité (WCAG 2.1 AA)** : cibles tactiles ≥ 48×48 dp, contrastes ≥ 4,5:1 (texte normal) / ≥ 3:1 (grands textes et composants), sémantique lecteur d’écran (TalkBack).
- **Internationalisation (i18n)** : minimum 2 langues (FR / EN) sur l’ensemble du parcours utilisateur.

---

## 2. Comparatif des 3 options (État de l'art)

| Critère | Option 1 : Flutter (Dart) | Option 2 : Kotlin (Jetpack Compose) | Option 3 : React Native (TS) |
|---|---|---|---|
| **Performance & Scalabilité** | Compilé AOT en ARM natif, moteur de rendu propre (Impeller), aucun bridge JS : fluidité constante. APK un peu plus lourd (embarque le moteur). | Natif pur, performance maximale et accès direct à toutes les API Android. Limité à Android (iOS nécessiterait une réécriture en Swift ou KMP). | JS exécuté par Hermes, vues natives via JSI/Fabric (New Architecture). Bonnes perfs, mais risque de saturation du thread JS sur écrans chargés. |
| **Sécurité & OAuth2 / OIDC** | Navigateur système + PKCE (`flutter_appauth` / flux navigateur), stockage sécurisé Android Keystore (`flutter_secure_storage`), pinning possible via `SecurityContext`. Dépendance aux plugins à surveiller (`SEC-DEPS`). | AppAuth-Android (librairie de référence OpenID Foundation), Android Keystore et Network Security Config natifs : chemin le plus direct. | `react-native-app-auth` (AppAuth natif + PKCE), stockage via `expo-secure-store` ou `react-native-keychain`. Arbre `npm` très large (surface supply-chain `SEC-DEPS` plus importante). |
| **Contrat OpenAPI / Typage** | Typage statique et null-safety. Modèles Dart alignés sur Pydantic v2 / OpenAPI v3 (ou génération via `openapi-generator` / `swagger_parser`). | Le plus mature : `openapi-generator` Kotlin (Retrofit/Ktor + `kotlinx.serialization`), typage fort de bout en bout. | TypeScript : types dérivés directement du schéma OpenAPI (`openapi-typescript`, `orval`), réutilisable avec un client Web TS. |
| **Vélocité & Courbe d'apprentissage** | Hot reload / Hot restart rapide, base de code unique (iOS en bonus quasi gratuit). Syntaxe Dart proche de Java/TS. | Courbe plus raide : cycle de vie Android, Gradle, Compose. Aucune réutilisation sur iOS. | Fast Refresh, compétences JS/TS partagées avec le Web, mais assemblage manuel de plusieurs briques et cassures fréquentes lors des montées de version natives. |
| **Écosystème & Accessibilité (WCAG)** | Écosystème `pub.dev` riche, i18n intégrée, arbre `Semantics` relié à TalkBack et tests automatisés (`meetsGuideline`, taille de cible, contraste). | Meilleur support natif TalkBack (Compose semantics), `strings.xml`, vérifications Espresso et Lint intégrées. | Props `accessibilityRole` / `accessibilityLabel` / `accessibilityState`, i18n via `i18next`, lint a11y (`eslint-plugin-react-native-a11y`). Qualité inégale selon les paquets npm. |

---

## 3. Preuve de concept pratique (`poc/mobile/`)

### Protocole du PoC
- **Hypothèse testée** : construire et lancer sur émulateur Android une même page d’accueil réaliste (en-tête, carte de synthèse, liste de routines avec interrupteur, activité récente, barre de navigation) avec les 3 technologies et la même sémantique d’accessibilité.
- **Périmètre dépôt** :
  - [`poc/mobile/poc_mobile_flutter`](../../poc/mobile/poc_mobile_flutter/lib/main.dart) (Flutter / Dart)
  - [`poc/mobile/poc_mobile_kotlin`](../../poc/mobile/poc_mobile_kotlin) (Kotlin / Jetpack Compose)
  - [`poc/mobile/poc_mobile_reactnative/area`](../../poc/mobile/poc_mobile_reactnative/area/App.tsx) (React Native / TypeScript)
- **Méthode** : même maquette, mêmes couleurs, mêmes données statiques, un fichier applicatif principal par techno, mêmes repères d’accessibilité (titres, labels de switch, rôles d’onglets).
- **Limites assumées du PoC** : écran statique ; la connexion dynamique au serveur, le client HTTP OpenAPI, l’authentification OIDC/PKCE et le switch i18n ont été validés ensuite dans l’application MVP (`mobile/`).

---

## 4. Choix final retenu : Flutter

### Justifications principales
1. **Le multi-plateforme élimine Kotlin** : un client Kotlin imposerait de maintenir une seconde base de code Swift pour iOS à fonctionnalités identiques.
2. **La performance native pure n’est pas critique** : le mobile consulte, pilote (toggle, exécution, dry-run) et suit les workflows, sans embarquer l’éditeur nodal (réservé au Web).
3. **Flutter plutôt que React Native (maîtrise de l’équipe)** : un membre de l’équipe maîtrise déjà Flutter en contexte professionnel et hackathon, garantissant une vélocité supérieure et moins de régressions d’intégration native qu’avec React Native.
4. **Accessibilité WCAG 2.1 AA vérifiable** : `Semantics` + TalkBack + `flutter_test` permettent de contrôler automatiquement les cibles ≥ 48 dp et les contrastes.

### Compromis acceptés et alternatives écartées
- **Compromis acceptés** : annotation explicite `Semantics` sur les widgets custom, suivi des dépendances `pubspec.lock` (`SEC-DEPS`), et cible iOS conservée comme bonus (build iOS nécessitant macOS/Xcode).
- **Alternatives écartées** :
  - **Kotlin natif** : meilleur outillage natif Android, mais coût d’un second client iOS rédhibitoire.
  - **React Native** : solide sur le partage TS avec le Web, mais écarté faute d’expérience équipe et en raison d’un arbre de dépendances npm plus exposé.
