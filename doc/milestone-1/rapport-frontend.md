# Rapport Techno & POC — Front-end (Web & Mobile)

> **Milestone 1 (Plan)** — Ce document compare les options Web & Mobile Android (sécurité incluse), présente la preuve pratique (POC) et justifie le choix final.
---
## 1. Besoins & Contraintes à Couvrir (Checklist Sujet)
- [ ] **Client Web** : Workflow builder visuel (canvas, étapes ou wizard justifié), mapping de données entre nœuds (`{{ trigger.key }}`), tableau de bord des exécutions.
- [ ] **Client Mobile Android** : Configuration dynamique de l'URL du serveur, suivi et activation/désactivation des workflows (**le builder est exclu du mobile**).
- [ ] **Séparation stricte** : Pas de framework full-stack mélangeant rendu UI et logique métier serveur.
- [ ] **Accessibilité (WCAG 2.1 AA)** : Conformité niveau AA sur Web et Mobile + rapport d'audit commité (outil, écrans, corrections, restes justifiés).
- [ ] **Internationalisation (i18n)** : Minimum 2 langues sur tout le parcours principal (inscription → création d'un AREA).
---
## 2. Comparatif des Alternatives Mobile (État de l'art)
<table header-row="true">
<colgroup>
<col>
<col>
<col>
<col width="165.140625">
</colgroup>
<tr>
<td>Critères d'Évaluation</td>
<td>Option 1 : Flutter</td>
<td>Option 2 : Kotlin</td>
<td>Option 3 : React Native</td>
</tr>
<tr>
<td>**Performance & Scalabilité**</td>
<td>Code Dart compilé en AOT (natif ARM), moteur de rendu propre (Impeller), pas de pont JS : fluidité stable. APK plus lourd (embarque le moteur). Scalabilité via architecture en couches + gestion d'état (Riverpod, Bloc).</td>
<td>Natif pur (Jetpack Compose), performances maximales et accès direct à toutes les API Android. Android uniquement : l'iOS demanderait une réécriture (ou KMP).</td>
<td>JavaScript exécuté par Hermes, rendu en vues natives ; la New Architecture (JSI/Fabric), par défaut dans les versions récentes, supprime l'ancien pont asynchrone. Bonnes performances, mais le thread JS peut devenir un goulot sur les écrans chargés.</td>
</tr>
<tr>
<td>**Sécurité & Auth OAuth2 / OIDC**</td>
<td>`flutter_appauth` (enveloppe d'AppAuth : navigateur système + **PKCE**, pas de WebView), `flutter_secure_storage` (chiffrement adossé à l'Android Keystore), pinning possible via `SecurityContext`. Risque : dépendance à des plugins tiers à surveiller (lié à SEC-DEPS).</td>
<td>AppAuth-Android (bibliothèque de référence de l'OpenID Foundation), Android Keystore, Network Security Config pour le pinning : chemin le plus direct et le plus documenté.</td>
<td>`react-native-app-auth` (AppAuth natif, PKCE, navigateur système), stockage via `expo-secure-store` ou `react-native-keychain` (Keystore). Pinning via lib tierce ou configuration native. Arbre de dépendances npm très large : surface supply chain plus importante (SEC-DEPS).</td>
</tr>
<tr>
<td>**Contrat OpenAPI / Typage**</td>
<td>Dart : typage statique et null-safety. Clients générés via `openapi-generator` (dart-dio) ou `swagger_parser`, avec `build_runner`. Qualité des générateurs Dart un peu moins mature : à valider en PoC.</td>
<td>Le plus mature : `openapi-generator` Kotlin (Retrofit/Ktor + kotlinx.serialization), typage fort de bout en bout.</td>
<td>TypeScript : types dérivés directement de la spec (`openapi-typescript`, `orval`), excellente ergonomie. Typage vérifié à la compilation uniquement ; réutilisable avec un client web en TypeScript.</td>
</tr>
<tr>
<td>**Vélocité & Courbe d'apprentissage**</td>
<td>Hot reload, une seule base de code (iOS en bonus quasi gratuit). Dart proche de Java/TS. Il faut apprendre l'arbre de widgets et la gestion d'état.</td>
<td>Courbe plus raide : cycle de vie Android, Gradle, Compose. Pas de réutilisation pour iOS. Excellent outillage (Android Studio) mais émulateur lourd.</td>
<td>Fast Refresh, compétences JS/TS partagées avec le web. Il faut assembler soi-même plusieurs briques (navigation, icônes, zones sûres) ; les montées de version et modules natifs sont une source fréquente de casse.</td>
</tr>
<tr>
<td>**Écosystème & Accessibilité (WCAG)**</td>
<td>pub.dev riche ; i18n officielle (`flutter_localizations`/`intl`, fichiers ARB). Accessibilité via l'arbre `Semantics` relié à TalkBack ; widgets personnalisés à annoter à la main. Tests automatisés possibles (`meetsGuideline` : taille des cibles, contraste, labels) + Accessibility Scanner.</td>
<td>Meilleur support natif de TalkBack (sémantique Compose), strings.xml pour l'i18n, vérifications d'accessibilité Espresso et Lint intégrées.</td>
<td>Props `accessibilityRole` / `accessibilityLabel` / `accessibilityState` mappées sur les vues natives (TalkBack), i18n via `i18next`, lint a11y (`eslint-plugin-react-native-a11y`) + Accessibility Scanner. Écosystème npm immense mais de qualité inégale.</td>
</tr>
</table>
## 2.1 Preuve pratique (PoC) - Mobile
- **Hypothèse / point critique testé** : une même page d'accueil réaliste (en-tête, carte d'appel à l'action, liste de routines activables/désactivables, activité récente, barre de navigation à 4 onglets) peut être construite et lancée sur un émulateur Android avec chacune des trois technos, avec la même sémantique d'accessibilité. Cela couvre les besoins du client mobile du sujet : lister, activer/désactiver et suivre les workflows.
- **Branche / dossier Git** : branche `poc/mobile`, dossiers `poc/mobile/poc_mobile_flutter`, `poc/mobile/poc_mobile_kotlin` et `poc/mobile/poc_mobile_reactnative`.
- **Protocole** : même maquette, mêmes couleurs, mêmes données en dur, un seul fichier de code applicatif par techno, mêmes éléments d'accessibilité (titres, libellé des switchs, rôle des onglets).
- **Limites du PoC** : écran statique. L'authentification OIDC/PKCE, la génération du client OpenAPI et l'i18n n'ont pas été testées ici ; elles seront validées avant le MVP.
## 2.2 Choix Final & Compromis - Mobile
- **Stack retenue** : **Flutter** (Dart), cible Android, potentiellement iOS en bonus.
- **Justification du choix** :
	1. **Le cross-platform est requis, ce qui écarte Kotlin.** Le produit pourrait être publié sur les stores à l'issue du projet. Avec Kotlin, publier sur iOS imposerait un second client en Swift, soit **deux bases de code à maintenir en parallèle** pour des fonctionnalités identiques. Flutter et React Native évitent cette duplication.
	2. **Les performances natives ne sont pas un besoin.** Le client mobile consulte et active des workflows : le builder est exclu du mobile. Cela renforce le choix du cross-platform sur la performance brute.
	3. **Flutter plutôt que React Native : maîtrise de l'équipe.** Un membre a déjà pratiqué Flutter en entreprise et a participé à un hackathon visant à définir la faisabilité d’une application mobile en interne. Cette problématique a donc soulevé la question: “Quelle stack utiliser pour le front-end ?” Flutter a gagné par majorité écrasante à la suite des démonstrations de fin de Hackathon. En effet, si un géant  de l’épargne retraitre tel que AG2R LA MONDIALE développe son front-end mobile en flutter, pourquoi pas nous ?
	4. **L'accessibilité reste atteignable.** `Semantics` + TalkBack + `meetsGuideline` permettent un audit WCAG AA vérifiable, même si cela demande plus de travail manuel que Compose natif.
- **Compromis & Limites acceptés** :
	- Accessibilité moins native que Compose : tests `meetsGuideline` en CI + audit TalkBack documenté.
	- Auth OIDC et stockage des jetons via des plugins tiers : navigateur système + PKCE, versions figées dans `pubspec.lock`.
	- Générateurs OpenAPI Dart moins matures : PoC de génération prévu avant le MVP.
	- Pas de build iOS sans macOS/Xcode : iOS reste un bonus du sujet.
- **Alternatives écartées** :
	- **Kotlin natif** : meilleur sur la sécurité, OpenAPI et l'accessibilité native, mais écarté à cause du coût d'un second client iOS.
	- **React Native** : sérieux concurrent (TypeScript partageable avec le web, écosystème plus vaste), écarté pour ce projet faute de pratique dans l'équipe.
## 2.3 Résultat
![](https://prod-files-secure-euc1.s3.eu-central-1.amazonaws.com/df1e0947-4cd7-811f-af1c-000362f4d960/681eeac3-f456-4a8e-87e1-a190b519b943/image.png?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=ASIAZI2LB4665MV6YXR4%2F20261201%2Feu-central-1%2Fs3%2Faws4_request&X-Amz-Date=20261201T102344Z&X-Amz-Expires=3600&X-Amz-Security-Token=IQoJb3JpZ2luX2VjEGkaDGV1LWNlbnRyYWwtMSJHMEUCIQCTZDsrrgN3rCo%2FFTvHO5%2FsjgVpdpZlgXS8lkaMURP5ZAIgajLYptaY5miQ1AVltxcK6bs67H7%2BJl8BAewV10L8ky0qggQIMhAAGgw2Mzc0MjMxODM4MDUiDHd0eKSmUsfe8EyysirfA%2F7Z6b%2FOlBS6d2NHkILP%2B9CuF1vFpzrEcWaTUt7ysYhkdgUx8D5lG0PDQ8TyJTJYtlaO1ljfc8L7jds31kgkCyZM%2FYl0PXHN4XuqAAiqqMMDUU3ci2XVtKcQAaBtWD9%2FkHg4qr%2FgspJ%2BukUECP2B%2Bhghomgge8AwmFeNzVREpoE%2FwKb11n05gs6oiH%2Be3nBgUqCgPicYihLIzNHycbEoFjqQLjzoiOMiUrgijM2bfcllsUBqhbuvSxt7H8WdhaVHGL8zLG3G0uhtUnqjsYNfjFKeV7GGKNlH3XBUPTyV1ErjZ05WXLh7FxMfpHqCPX1cml%2FOqrsLr0DWIS2%2F4%2F1C5F8NYUW7UjZFGENn3JgDeanLm4HEgo8ZCEIgigK9DgGa8eb6LnQYbK2bWSw9mCvYaaimDVTCjKhMBtbIO5k%2Bt%2BT7ddRHFMvMVZsw9hoAGrJ781mv39T0uRUQtJI5MsvbPODiO7onZdgcxntqpB0dxaXEjVXFIXdyxYQE3wzzY2b%2BPvLSX7U%2F66s3z82XD1qUX5MyZEBHki2evtxXJMH1xsjLwSA%2F8%2BCUUYgC3a%2Fxutk8O9pkaCxpb05ibmmh8HACqgVQDOAdjkb3USMkziRfVcn0RFR4bKiTP%2FWLaS7avlZ9MJKjutgGOqUB2%2BeaG02HEYIwqT1apVXW9Vu6m55Y%2BriGI%2BThxJXgUrJ%2BGsbbjveqkKzpqRjwFOqN15ua2Vosgey2aE8fn9XoBSgHgq79QxJJ5F9pxxSJCtCG3aDPj%2B6eHJBTKahBcZltyBMKdVg%2BdnaYFG6hIt9I3Kv%2BQdGM4mDO11Pbi9q%2BdedMeomT2Q7GSK0xi8oMPxfWLEQ3rd1kpXIqy5s1UgAKjWikflf7&X-Amz-Signature=a967885e55a9f97d6e8033eb5b38e24e8eb706b5b9227aba5890539bb765b491&X-Amz-SignedHeaders=host&x-amz-checksum-mode=ENABLED&x-id=GetObject#notion_record=block.425e0947-4cd7-80c0-9fe3-e6355589f067.df1e0947-4cd7-811f-af1c-000362f4d960)
![](https://prod-files-secure-euc1.s3.eu-central-1.amazonaws.com/df1e0947-4cd7-811f-af1c-000362f4d960/d9ab331a-4423-4b76-bf3f-cfb61842afbe/image.png?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=ASIAZI2LB4665MV6YXR4%2F20261201%2Feu-central-1%2Fs3%2Faws4_request&X-Amz-Date=20261201T102344Z&X-Amz-Expires=3600&X-Amz-Security-Token=IQoJb3JpZ2luX2VjEGkaDGV1LWNlbnRyYWwtMSJHMEUCIQCTZDsrrgN3rCo%2FFTvHO5%2FsjgVpdpZlgXS8lkaMURP5ZAIgajLYptaY5miQ1AVltxcK6bs67H7%2BJl8BAewV10L8ky0qggQIMhAAGgw2Mzc0MjMxODM4MDUiDHd0eKSmUsfe8EyysirfA%2F7Z6b%2FOlBS6d2NHkILP%2B9CuF1vFpzrEcWaTUt7ysYhkdgUx8D5lG0PDQ8TyJTJYtlaO1ljfc8L7jds31kgkCyZM%2FYl0PXHN4XuqAAiqqMMDUU3ci2XVtKcQAaBtWD9%2FkHg4qr%2FgspJ%2BukUECP2B%2Bhghomgge8AwmFeNzVREpoE%2FwKb11n05gs6oiH%2Be3nBgUqCgPicYihLIzNHycbEoFjqQLjzoiOMiUrgijM2bfcllsUBqhbuvSxt7H8WdhaVHGL8zLG3G0uhtUnqjsYNfjFKeV7GGKNlH3XBUPTyV1ErjZ05WXLh7FxMfpHqCPX1cml%2FOqrsLr0DWIS2%2F4%2F1C5F8NYUW7UjZFGENn3JgDeanLm4HEgo8ZCEIgigK9DgGa8eb6LnQYbK2bWSw9mCvYaaimDVTCjKhMBtbIO5k%2Bt%2BT7ddRHFMvMVZsw9hoAGrJ781mv39T0uRUQtJI5MsvbPODiO7onZdgcxntqpB0dxaXEjVXFIXdyxYQE3wzzY2b%2BPvLSX7U%2F66s3z82XD1qUX5MyZEBHki2evtxXJMH1xsjLwSA%2F8%2BCUUYgC3a%2Fxutk8O9pkaCxpb05ibmmh8HACqgVQDOAdjkb3USMkziRfVcn0RFR4bKiTP%2FWLaS7avlZ9MJKjutgGOqUB2%2BeaG02HEYIwqT1apVXW9Vu6m55Y%2BriGI%2BThxJXgUrJ%2BGsbbjveqkKzpqRjwFOqN15ua2Vosgey2aE8fn9XoBSgHgq79QxJJ5F9pxxSJCtCG3aDPj%2B6eHJBTKahBcZltyBMKdVg%2BdnaYFG6hIt9I3Kv%2BQdGM4mDO11Pbi9q%2BdedMeomT2Q7GSK0xi8oMPxfWLEQ3rd1kpXIqy5s1UgAKjWikflf7&X-Amz-Signature=ecfcc81ad670b302618d83ff49f039ad463772fe8ec0c7515c97125718927ab5&X-Amz-SignedHeaders=host&x-amz-checksum-mode=ENABLED&x-id=GetObject#notion_record=block.428e0947-4cd7-8074-bc82-e123bae1b632.df1e0947-4cd7-811f-af1c-000362f4d960)
## 3. Comparatif des Alternatives Web (État de l'art)
<table header-row="true">
<tr>
<td>Critères d'Évaluation</td>
<td>Option 1 : React + Vite (TS)</td>
<td>Option 2 : Angular (TS)</td>
<td>Option 3 : Svelte 5 + Vite (TS)</td>
</tr>
<tr>
<td>**Performance & Scalabilité**</td>
<td>Build ultra-rapide (Vite), Virtual DOM performant. Architecture modulaire qui scale très bien si les conventions (state, routing) sont cadrées dès le début.</td>
<td>Très robuste pour la scalabilité en équipe grâce à son architecture stricte. Bundle initial plus lourd et temps de compilation plus long que Vite.</td>
<td>Meilleures performances brutes (compilé sans Virtual DOM, bundle très léger). Scalabilité fluide sur petits/moyens projets, moins éprouvée sur de très grosses apps.</td>
</tr>
<tr>
<td>**Sécurité & Auth OAuth2 / OIDC**</td>
<td>Échappement JSX natif contre les XSS. Libs OIDC matures (`oidc-client-ts`) et gestion propre des tokens via intercepteurs HTTP (Axios/Fetch).</td>
<td>**Très fort** : `DomSanitizer` strict natif (XSS), protection CSRF intégrée, intercepteurs HTTP natifs et libs OIDC solides (`angular-auth-oidc-client`).</td>
<td>Échappement natif des templates contre les XSS. Peu de wrappers OIDC dédiés : nécessite d'intégrer `oidc-client-ts` manuellement en TS vanilla.</td>
</tr>
<tr>
<td>**Contrat OpenAPI / Typage**</td>
<td>Excellent support TypeScript. Génération fluide des types et appels API avec `openapi-typescript` couplé à `TanStack Query`.</td>
<td>TypeScript natif et obligatoire. `openapi-generator` génère directement des Services Angular et des modèles typés prêts à être injectés.</td>
<td>Bon support TypeScript. Compatible avec `openapi-typescript` et `fetch` natif, mais moins d'outillage dédié comparé à React ou Angular.</td>
</tr>
<tr>
<td>**Vélocité & Courbe d'apprentissage**</td>
<td>Prise en main rapide et très forte vélocité, mais demande un temps initial pour choisir et assembler les briques (routeur, formulaires, state).</td>
<td>Courbe d'apprentissage plus raide (RxJS, injection de dépendances, boilerplate), ce qui ralentit le démarrage du MVP mais limite la dette technique.</td>
<td>Très douce : syntaxe concise, peu de boilerplate et réactivité intuitive (`$state`). Permet de prototyper et d'itérer très rapidement.</td>
</tr>
<tr>
<td>**Écosystème & Accessibilité (WCAG)**</td>
<td>Le plus vaste du marché. Référence pour le workflow builder (`React Flow`) et l'accessibilité WCAG AA (`Radix UI`, `Shadcn/ui`, `React Aria`) + `react-i18next`.</td>
<td>*Angular CDK (a11y)* et *Angular Material* garantissent nativement le niveau WCAG AA. En revanche, moins de libs clés en main pour un éditeur de workflows.</td>
<td>Écosystème plus restreint. `Svelte Flow` existe pour le builder et `Bits UI` / `Melt UI` couvrent l'accessibilité, mais avec moins de composants prêts à l'emploi.</td>
</tr>
</table>
## 3.1 Preuve pratique (PoC) - Web
- **Hypothèse / Point critique testé** : Rendu du dashboard et création de routines *Action → REAction* sous la DA **neuille** à iso-périmètre sur **React 19 + Vite**, **Svelte 5** et **Angular 22** (réactivité, poids du bundle et vitesse de build).
- **Branche / Dossier Git du POC** :  `poc/web` 
- **Ce qui a été testé & observé** : **React + Vite** offre le build le plus rapide (**185 ms** contre **296 ms** Svelte et **4,02 s** Angular) avec seulement **24 dépendances** (contre **249** sur Angular, qui lève en plus des warnings `EBADENGINE` sur Node 25). Limite de React : bundle plus lourd que Svelte (**73,7 kB** vs **25,9 kB** gzip) et cadre non imposé, compensés par du `React.lazy` et une structure modulaire stricte.<br><br>
---
## 3.2 Choix Final & Compromis (Trade-offs) - Web
- **Stack retenue** : *React + typescript + Vite*
- **Justification du choix** : vous pouvez retrouvez l’entiereté de la démarche nous menant au choix de cette techno dans le fichier:  `poc\web\Technical_choice.md` 
- **Compromis & Limites acceptées** : React alourdit légèrement le bundle initial avec son Virtual DOM (\~74 kB gzip contre \~26 kB pour Svelte), impose d'assembler et cadrer soi-même des librairies tierces (routing, formulaires, cache API) et demande de la rigueur sur les Hooks pour éviter les re-renders inutiles.
## 3.3. Résultat
![](https://prod-files-secure-euc1.s3.eu-central-1.amazonaws.com/df1e0947-4cd7-811f-af1c-000362f4d960/4f7945a4-08bd-4758-8bd2-2fc0f4f8f859/image.png?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=ASIAZI2LB4665MV6YXR4%2F20261201%2Feu-central-1%2Fs3%2Faws4_request&X-Amz-Date=20261201T102344Z&X-Amz-Expires=3600&X-Amz-Security-Token=IQoJb3JpZ2luX2VjEGkaDGV1LWNlbnRyYWwtMSJHMEUCIQCTZDsrrgN3rCo%2FFTvHO5%2FsjgVpdpZlgXS8lkaMURP5ZAIgajLYptaY5miQ1AVltxcK6bs67H7%2BJl8BAewV10L8ky0qggQIMhAAGgw2Mzc0MjMxODM4MDUiDHd0eKSmUsfe8EyysirfA%2F7Z6b%2FOlBS6d2NHkILP%2B9CuF1vFpzrEcWaTUt7ysYhkdgUx8D5lG0PDQ8TyJTJYtlaO1ljfc8L7jds31kgkCyZM%2FYl0PXHN4XuqAAiqqMMDUU3ci2XVtKcQAaBtWD9%2FkHg4qr%2FgspJ%2BukUECP2B%2Bhghomgge8AwmFeNzVREpoE%2FwKb11n05gs6oiH%2Be3nBgUqCgPicYihLIzNHycbEoFjqQLjzoiOMiUrgijM2bfcllsUBqhbuvSxt7H8WdhaVHGL8zLG3G0uhtUnqjsYNfjFKeV7GGKNlH3XBUPTyV1ErjZ05WXLh7FxMfpHqCPX1cml%2FOqrsLr0DWIS2%2F4%2F1C5F8NYUW7UjZFGENn3JgDeanLm4HEgo8ZCEIgigK9DgGa8eb6LnQYbK2bWSw9mCvYaaimDVTCjKhMBtbIO5k%2Bt%2BT7ddRHFMvMVZsw9hoAGrJ781mv39T0uRUQtJI5MsvbPODiO7onZdgcxntqpB0dxaXEjVXFIXdyxYQE3wzzY2b%2BPvLSX7U%2F66s3z82XD1qUX5MyZEBHki2evtxXJMH1xsjLwSA%2F8%2BCUUYgC3a%2Fxutk8O9pkaCxpb05ibmmh8HACqgVQDOAdjkb3USMkziRfVcn0RFR4bKiTP%2FWLaS7avlZ9MJKjutgGOqUB2%2BeaG02HEYIwqT1apVXW9Vu6m55Y%2BriGI%2BThxJXgUrJ%2BGsbbjveqkKzpqRjwFOqN15ua2Vosgey2aE8fn9XoBSgHgq79QxJJ5F9pxxSJCtCG3aDPj%2B6eHJBTKahBcZltyBMKdVg%2BdnaYFG6hIt9I3Kv%2BQdGM4mDO11Pbi9q%2BdedMeomT2Q7GSK0xi8oMPxfWLEQ3rd1kpXIqy5s1UgAKjWikflf7&X-Amz-Signature=842062ad98486538a19c3ece8a1c80d888415022a1559d2ffcbfbe4c31f73c06&X-Amz-SignedHeaders=host&x-amz-checksum-mode=ENABLED&x-id=GetObject#notion_record=block.425e0947-4cd7-80a6-a9ee-c4d230749b30.df1e0947-4cd7-811f-af1c-000362f4d960)
