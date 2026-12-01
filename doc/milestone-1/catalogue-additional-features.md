# Catalogue Additional Features — Points & Critères de Validation

> **Source officielle** : `area-additional_features.pdf` (`v6.4.0`) & `area-project.pdf`.
> **Rappel quota (****`M = 4`****)** : Il faut sélectionner **D ≥ 8 points** au total.
> **Règle d'or** : Une feature ne rapporte ses points **que si TOUS ses critères d'acceptation sont observables en live**. Pour toute feature `SEC-*`, une fiche de preuve reproductible (`area-security_evidence.pdf`) est obligatoire.
---
## Tableau récapitulatif des 24 Additional Features
<table header-row="true">
<colgroup>
<col>
<col width="127">
<col>
<col>
<col>
<col width="840">
</colgroup>
<tr>
<td>ID</td>
<td>A faire ?</td>
<td>Domaine</td>
<td>Points (D)</td>
<td>Sujet</td>
<td>Ce qu'il faut pour valider les points (Critères officiels)</td>
</tr>
<tr>
<td>**AI-EVAL**</td>
<td>Oui (Medium)</td>
<td>AI</td>
<td>**2**</td>
<td>Model evaluation *(requiert **`AI-NODE`**)*</td>
<td>Jeu de données labellisé commité (≥ 15 exemples) + doc de provenance ; commande reproductible calculant une métrique ; exécution sur l'implémentation déterministe comme contrôle stable ; ≥ 2 mesures datées montrant l'évolution et identifiant le modèle ; doc liant besoin, implémentation, métrique et limites.</td>
</tr>
<tr>
<td>**AI-GUARD**</td>
<td>Non</td>
<td>AI</td>
<td>**2**</td>
<td>Prompt injection defense</td>
<td>Corpus commité (≥ 20 payloads d'attaque + effet attendu) exécuté en 1 commande prouvant que les clés déclarées restent intactes ; contenu tiers jamais traité comme instruction ; liste fixe/documentée des catégories PII retirées ; 3 identifiants plantés absents de la requête sortante et restaurés octet par octet en sortie ; log des tentatives bloquées (date + AREA) ; démontré sur une implémentation déterministe (sans modèle).</td>
</tr>
<tr>
<td>**AI-MULTIMODAL**</td>
<td>Potentiellement</td>
<td>AI</td>
<td>**2**</td>
<td>Multimodal inputs</td>
<td>Un nœud convertit audio ou image en texte publié via le mécanisme standard `{{ node.key }}` et consommé par un nœud suivant ; modèle de données cohérent ; mode déterministe (même entrée → même texte sans appel modèle) ; limites de taille/durée documentées et refus explicite si dépassées ; format non supporté refusé proprement sans crasher la chaîne ; politique de rétention/stockage documentée et vérifiable.</td>
</tr>
<tr>
<td>**AI-NODE**</td>
<td>Oui (High)</td>
<td>AI</td>
<td>**3**</td>
<td>Autonomous AI node</td>
<td>Nœud IA intégré au mécanisme standard de workflow et `{{ key }}` ; abstraction derrière une interface avec implémentation réelle + déterministe (switch par config) ; runs déterministes 100% reproductibles hors ligne ; coûts bornés par config (quotas, timeouts, limites de taille) avec erreur visible ; cache évitant un 2e appel sortant sur entrée identique ; mode dry-run exposant la requête sans l'envoyer ; ≥ 2 cas d'usage documentés ; clés publiées déclarées par instance (référence invalide refusée à la sauvegarde).</td>
</tr>
<tr>
<td>**AI-PROMPT**</td>
<td>Oui </td>
<td>AI</td>
<td>**1**</td>
<td>Prompt versioning</td>
<td>Prompts stockés hors du code source dans un artefact versionné (ID de version + date) ; version choisie par config avec rollback sans toucher au code ; 1 commande compare 2 versions côte à côte sur ≥ 10 entrées commitées (sans appel modèle, sur mode déterministe) ; ≥ 2 comparaisons datées commitées avec leurs IDs de version.</td>
</tr>
<tr>
<td>**AI-REVIEW**</td>
<td>Oui</td>
<td>AI</td>
<td>**2**</td>
<td>Human validation (HITL)</td>
<td>Le nœud suspend l'exécution (rien après ne s'exécute) et survit à un redémarrage serveur ; le Web liste les validations en attente, permet d'éditer la valeur avant approbation (transmise via `{{ key }}`) et reprend la chaîne ; un rejet termine le run en état `rejected` (distinct de `failed`) ; timeout configurable (testé à 1 min par le jury) menant à l'état terminal configuré ; le Mobile liste les reviews en attente (action Web-only) ; démontré sans appel modèle (valeur constante).</td>
</tr>
<tr>
<td>**ENG-ADMIN**</td>
<td>Potentiellement</td>
<td>ENG</td>
<td>**2**</td>
<td>Administration area</td>
<td>Espace protégé par un rôle admin (refusé à un user normal) ; inspection et désactivation d'users et de services (user désactivé ne peut plus se connecter, AREA d'un service désactivé ne se déclenchent plus) ; inspection des AREA d'un user sans exposer ses tokens tiers ; actions d'admin modifiant l'état auditées (acteur + timestamp) ; lien vers les logs d'exécution sans duplication si `SYS-OBS` est pris.</td>
</tr>
<tr>
<td>**ENG-ADR**</td>
<td>Oui</td>
<td>ENG</td>
<td>**1**</td>
<td>Architecture decision records</td>
<td>≥ 3 ADR significatifs commités (dont 1 sur le moteur de workflow), expliquant pourquoi ils méritent un ADR ; chacun contient contexte, alternatives réelles (rejetées *pour ce projet*), décision et conséquences ; datés avec statut (et lien de remplacement si *superseded*) ; chaque membre du groupe sait expliquer à quoi ressemblerait le produit sous une alternative rejetée.</td>
</tr>
<tr>
<td>**ENG-ASYNC**</td>
<td>Oui (High)</td>
<td>ENG</td>
<td>**3**</td>
<td>Asynchronous execution</td>
<td>Exécution des workflows hors de la requête HTTP (réponse immédiate) ; broker/queue justifié ; worker séparé arrêtable puis redémarrable sans perdre les jobs en attente ; appels tiers bornés par des timeouts documentés ; capacité/concurrence des workers configurable sans modifier le code.</td>
</tr>
<tr>
<td>**ENG-EXT**</td>
<td>Non</td>
<td>ENG</td>
<td>**2**</td>
<td>Extensible connectors</td>
<td>Interface commune documentée (validation + exécution) ; enregistrement des types au démarrage, isolés du moteur (zéro chargement dynamique tiers) ; commit du dernier nœud prouvant que le moteur n'a pas été modifié ; `HOWTOCONTRIBUTE.md` reproductible (le jury vous fait ajouter un nœud trivial en soutenance) ; nouvelle Action/REAction visible dans `/about.json` sans 2e catalogue codé en dur.</td>
</tr>
<tr>
<td>**ENG-RETRY**</td>
<td>Non (mais cool à faire)</td>
<td>ENG</td>
<td>**2**</td>
<td>Retries and idempotency</td>
<td>Retries automatiques bornés avec backoff croissant (annoncés avant test) ; ne nécessite pas de broker (`ENG-ASYNC` non requis) ; protection d'idempotence sur REAction à effet de bord (expliquée) ; jobs épuisés stockés en *dead-letter store* inspectable et rejouable ; le jury lève la panne et rejoue un job dead-lettered avec succès ; politique (tentatives/délais) configurable ; explication du lien retry/persistance/idempotence.</td>
</tr>
<tr>
<td>**ENG-TEMPLATES**</td>
<td>Oui (essentielle)</td>
<td>ENG</td>
<td>**3**</td>
<td>Shareable templates</td>
<td>Export d'un AREA depuis le Web en 1 fichier portable sans aucun token/credential ; import par un autre user avec binding sur ses propres abonnements ; abonnement manquant signalé par son nom (rien créé) ; fichier altéré ou invalide rejeté à l'import (rien créé) ; format documenté et versionné (avec politique de rétrocompatibilité).</td>
</tr>
<tr>
<td>**SEC-AUTH**</td>
<td>Oui</td>
<td>SEC</td>
<td>**2**</td>
<td>Authentication hardening</td>
<td>Allow-list exacte des URLs de redirection (cible proche mais invalide rejetée) ; callback non sollicité ou rejoué rejeté (explication) ; protection contre l'interception de code OAuth2 (PKCE, mécanisme + limites expliqués) ; mêmes protections prouvées sur le **Mobile** ; rate-limiting documenté sur login/register (statut HTTP dédié + `Retry-After` prouvé par replay de boucle d'attaque) ; pas de blocage définitif d'un user légitime ; logs des blocages (IP + heure, **jamais le mot de passe**) + ≥ 2 indicateurs d'attaque documentés.</td>
</tr>
<tr>
<td>**SEC-CRYPTO**</td>
<td>Oui (High)</td>
<td>SEC</td>
<td>**2**</td>
<td>Encryption at rest</td>
<td>Preuve de ce qu'exposait un dump BDD avant chiffrement ; tokens tiers chiffrés au repos par algorithme authentifié (AEAD, lisible en base sous forme chiffrée) ; clé hors code/repo/BDD avec provisioning documenté ; **0 token** (en clair ou chiffré) dans les logs d'un run complet ; rotation de clé documentée ; altération d'1 octet du ciphertext détectée et rejetée en live.</td>
</tr>
<tr>
<td>**SEC-DEPS**</td>
<td>Oui </td>
<td>SEC</td>
<td>**1**</td>
<td>Dependency scanning</td>
<td>Scan automatique des vulnérabilités sur serveur **et les 2 clients** à chaque contribution (CI, hook ou cron) ; seuil de sévérité bloquant prouvé dans l'historique CI ou en live ; dernier rapport accessible et vulnérabilité la plus critique expliquée ; exceptions documentées (justification + mesures compensatoires) ; processus de veille sur nouvelles CVE expliqué.</td>
</tr>
<tr>
<td>**SEC-GDPR**</td>
<td>Non (mais cool à faire)</td>
<td>SEC</td>
<td>**2**</td>
<td>Personal data compliance</td>
<td>Inventaire des données personnelles commité (finalité, stockage, rétention) ; export machine-readable depuis le client Web ; suppression de compte effaçant toutes les données perso (sauf exceptions documentées) et révoquant/détruisant les tokens OAuth2 ; rétention des logs d'exécution documentée et appliquée techniquement ; gestion de la suppression dans les backups documentée.</td>
</tr>
<tr>
<td>**SEC-SSRF**</td>
<td></td>
<td>SEC</td>
<td>**2**</td>
<td>SSRF protection</td>
<td>Démonstration de l'attaque avant protection sur une cible contrôlée ; rejet des IPs privées, loopback et réservées (≥ 3 testées par le jury) ; protection contre le DNS rebinding (TOCTOU) + limites documentées ; redirections bloquées ou revalidées ; allow-list stricte des schémas (`https`/`http`) ; log d'audit des appels bloqués ; timeout et taille max de réponse bornés et démontrés.</td>
</tr>
<tr>
<td>**SEC-THREAT**</td>
<td></td>
<td>SEC</td>
<td>**3**</td>
<td>Threat modeling</td>
<td>Threat model couvrant exécution de workflows et appels sortants (méthode nommée : actifs, points d'entrée, frontières de confiance) ; 1 chaîne d'attaque complète documentée étape par étape (framework reconnu) avec mitigation (implémentée ou non) et opportunité de détection ; chaîne rejouée en environnement contrôlé avec preuves ; ≥ 2 indicateurs de détection implémentés et déclenchés au replay.</td>
</tr>
<tr>
<td>**SYS-BACKUP**</td>
<td>Oui (mais pas obligatoire)</td>
<td>SEC/SYS</td>
<td>**2**</td>
<td>Backup and restore</td>
<td>Backups BDD horodatés automatiques stockés **hors du conteneur BDD** ; restauration en **1 seule commande/script documentée** ; le jury détruit des données et constate la restauration complète en live ; perte de données maximale (RPO) calculée selon la fréquence ; tokens tiers chiffrés dans les backups (ou protection documentée).</td>
</tr>
<tr>
<td>**SYS-HEALTH**</td>
<td>Oui</td>
<td>SYS</td>
<td>**1**</td>
<td>Health checks</td>
<td>Endpoint HTTP machine-readable détaillant chaque dépendance séparément (BDD, providers auth, worker/hooks) ; panne d'une dépendance requise → statut KO ; le jury coupe le conteneur BDD et la voit identifiée ; checks bornés (réponse **\< 1 s** même si dépendance injoignable) ; aucun secret, connection string ou stacktrace exposé.</td>
</tr>
<tr>
<td>**SYS-K8S**</td>
<td>Oui</td>
<td>SYS</td>
<td>**3**</td>
<td>Container orchestration</td>
<td>Manifests K8s versionnés (deployments, services, ingress/entrypoint, config, secrets) ; produit fonctionnel sur cluster en soutenance et Web accessible via l'entrypoint ; serveur multi-réplicas survivant à la suppression d'un pod par le jury ; config/secrets injectés via objets K8s (sans nécessiter `SYS-HEALTH` ni `SYS-SECRETS`) ; diagnostic CLI d'un composant volontairement cassé.</td>
</tr>
<tr>
<td>**SYS-OBS**</td>
<td>Oui</td>
<td>SYS</td>
<td>**3**</td>
<td>Observability</td>
<td>Historique persisté et **immuable** de chaque run (AREA, user, timing, nœuds + entrées/sorties, résultat) ; métriques (nb runs, taux d'échec, durée) exposées en HTTP au format standard (ex. Prometheus) ; dashboard pré-provisionné démarrant avec la stack sans setup manuel ; vue Web montrant l'activité et l'AREA qui échoue le plus ; historique, métriques et vues Web lisent la même source de vérité.</td>
</tr>
<tr>
<td>**SYS-RELEASE**</td>
<td></td>
<td>SYS</td>
<td>**2**</td>
<td>Release automation</td>
<td>Chaque merge sur `main` build les images serveur & web **1 seule fois**, les tague par commit SHA et les pousse sur un registry ; un tag de version crée automatiquement une Release (images + APK Android + changelog) ; déploiement utilisant les images publiées (zéro build sur cible) avec version/commit vérifiable sur l'app ; rollback automatique si le check post-déploiement échoue ; redéploiement d'une ancienne release en 1 commande ; badge de statut CI live dans `README.md`.</td>
</tr>
<tr>
<td>**SYS-SECRETS**</td>
<td>Oui</td>
<td>SYS</td>
<td>**1**</td>
<td>Secrets management</td>
<td>Scan de secrets propre sur tout l'historique Git (ou anciens secrets révoqués avec preuve) ; `.env.example` complet avec descriptions et placeholders ; un `git clone` frais configuré via `.env.example` démarre tout le produit ; secrets injectés via env/orchestrateur (jamais commités ni bakés dans les images) ; **0 secret** dans les logs d'un run complet (`grep` par le jury).</td>
</tr>
</table>
<database url="https://app.notion.com/p/423e09474cd7816581ccc26a4862942f" inline="false" data-source-url="collection://423e0947-4cd7-818c-a017-000bb70d5d1d">📋 Kanban - Additional Features (D ≥ 8)</database>

---

## 📋 Kanban — Additional Features (D ≥ 8)

| Feature | Statut | Priorité | Difficulté | Points (D) | Domaine | Assigné à | Critères de validation |
|---|---|---|---|---|---|---|---|
| SYS-RELEASE — Release automation | VALIDE | P1 - Haute | 2 - Moyen | 2 | SYS | Crabe | Build 1 fois sur main + tag commit SHA + registry ; release auto sur tag (images + APK + changelog) ; rollback auto si check échoue ; redéploiement 1 cmd ; badge README. |
| SYS-SECRETS — Secrets management | VALIDE | P1 - Haute | 1 - Facile | 1 | SYS | Crabe | Scan secrets propre sur tout l'historique Git ; .env.example complet ; fresh git clone démarre tout ; injection via env/orchestrateur ; 0 secret dans les logs (grep live). |
| SYS-K8S — Container orchestration | VALIDE | P2 - Moyenne | 3 - Difficile | 3 | SYS | Jo et Crabe | Manifests K8s versionnés ; cluster live accessible via entrypoint ; multi-réplicas survivant à la suppression d'un pod ; config/secrets K8s ; diagnostic CLI live. |
| SYS-OBS — Observability | VALIDE | P2 - Moyenne | 3 - Difficile | 3 | SYS | Crabe | Historique immuable (AREA/user/timing/nodes/outcome) ; métriques HTTP (Prometheus) ; dashboard pré-provisionné sans setup manuel ; vue Web ; source unique. |
| SYS-BACKUP — Backup and restore | VALIDE | P2 - Moyenne | 2 - Moyen | 2 | SYS | Gregoire | Backups horodatés hors conteneur BDD ; restauration en 1 commande ; test destructif en live devant le jury ; RPO calculé ; tokens chiffrés dans les backups. |
| SYS-HEALTH — Health checks | VALIDE | P1 - Haute | 1 - Facile | 1 | SYS | Jo | Endpoint HTTP détaillant DB/auth/hooks séparément ; statut KO si dépendance coupée en live ; réponse < 1 s même si injoignable ; 0 secret/stacktrace exposé. |
| SEC-SSRF — SSRF protection | VALIDE | P3 - Basse | 2 - Moyen | 2 | SEC |  | Preuve attaque avant protection ; rejet IPs privées/loopback/réservées (≥3 testées) ; anti-DNS rebinding ; redirections/schémas contrôlés ; log blocages ; timeout+taille max. |
| ENG-TEMPLATES — Shareable templates | VALIDE | P2 - Moyenne | 3 - Difficile | 3 | ENG | Jo et Crabe | Export Web portable sans tokens ; import par un autre user + binding sur ses services ; service manquant signalé par nom ; template invalide rejeté ; format versionné. |
| SEC-GDPR — Personal data compliance | VALIDE | P3 - Basse | 2 - Moyen | 2 | SEC |  | Inventaire données commité ; export machine-readable sur Web ; suppression compte effaçant données + tokens OAuth2 ; rétention logs appliquée ; politique backups. |
| SEC-AUTH — Authentication hardening | VALIDE | P2 - Moyenne | 2 - Moyen | 2 | SEC | Gregoire | Allow-list redirect_uri + anti-replay callback + PKCE (Web ET Mobile) ; rate-limiting 429 + Retry-After sur login/register ; logs IP+heure sans mot de passe + 2 indicateurs. |
| SEC-DEPS — Dependency scanning | VOIR PLUS TARD | P3 - Basse | 1 - Facile | 1 | SEC |  | Scan auto serveur + 2 clients en CI ; seuil de sévérité bloquant ; rapport accessible + explication faille critique ; exceptions documentées ; veille CVE. |
| SEC-CRYPTO — Encryption at rest | VALIDE | P1 - Haute | 2 - Moyen | 2 | SEC | Gregoire | Preuve dump avant chiffrement ; tokens chiffrés AEAD (AES-256-GCM) ; clé hors code/repo/BDD ; 0 token dans les logs ; rotation documentée ; altération 1 octet détectée. |
| ENG-RETRY — Retries and idempotency | VALIDE | P3 - Basse | 2 - Moyen | 2 | ENG |  | Retries bornés + backoff configurable ; idempotence REAction expliquée ; dead-letter store inspectable et rejouable en live après correction de la panne. |
| ENG-EXT — Extensible connectors | VALIDE | P1 - Haute | 2 - Moyen | 2 | ENG | Crabe | Interface commune validation+exécution ; enregistrement au démarrage ; dernier nœud ajouté sans toucher au moteur ; HOWTOCONTRIBUTE.md suivi en live ; /about.json auto. |
| ENG-ASYNC — Asynchronous execution | VALIDE | P1 - Haute | 3 - Difficile | 3 | ENG | Jo et Crabe | Exécution hors requête HTTP ; broker/queue justifié (Redis) ; worker arrêtable/redémarrable sans perte de jobs ; timeouts tiers documentés ; capacité configurable. |
| ENG-ADMIN — Administration area | VALIDE | P2 - Moyenne | 2 - Moyen | 2 | ENG | Jawed | Rôle admin protégé ; inspecter/désactiver users et services sans exposer les tokens ; actions d'admin auditées (acteur + date) ; lien vers logs sans duplication. |
| ENG-ADR — Architecture decision records | À trier | P3 - Basse | 1 - Facile | 1 | ENG |  | ≥ 3 ADR commités (dont 1 sur le moteur de workflow) : contexte, alternatives rejetées pour ce projet, décision, conséquences, date/statut ; défendable par tous. |
| AI-EVAL — Model evaluation | VALIDE | P2 - Moyenne | 2 - Moyen | 2 | AI | Jo | Jeu de données labellisé (≥ 15 ex.) + doc provenance ; commande reproductible de métrique ; contrôle déterministe ; ≥ 2 mesures datées ; requiert AI-NODE. |
| AI-PROMPT — Prompt versioning | À trier | P1 - Haute | 1 - Facile | 1 | AI | Jawed | Prompts hors code avec version + date ; rollback par config ; 1 commande compare 2 versions sur ≥ 10 entrées (mode déterministe) ; ≥ 2 comparaisons datées commitées. |
| AI-NODE — Autonomous AI node | VALIDE | P1 - Haute | 3 - Difficile | 3 | AI | Jawed et Jo | Nœud IA intégré aux workflows ; switch réel/déterministe par config ; coûts bornés (quotas/timeouts) ; cache ; dry-run ; ≥ 2 cas d'usage ; clés déclarées par instance. |
| ENG-RETRY | VOIR PLUS TARD | P1 - Haute | 2 - Moyen | 2 | AI | Jo | Suspension persistante (survit redémarrage) ; édition avant approbation sur Web ; rejet distingué de failed ; timeout (1 min en démo) ; liste sur Mobile ; sans appel modèle. |
| AI-GUARD — Prompt injection defense | VALIDE | P3 - Basse | 2 - Moyen | 2 | AI |  | Corpus ≥ 20 payloads exécuté en 1 commande ; contenu tiers jamais traité en instruction ; 3 PII plantés masqués en sortie et restaurés ; logs des blocages ; mode déterministe. |
