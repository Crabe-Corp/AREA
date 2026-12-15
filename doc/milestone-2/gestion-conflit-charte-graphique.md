# Gestion & Résolution de Conflit — Choix de la Charte Graphique (DA)

- **Date** : 01–02 décembre 2026
- **Milestone** : Milestone 2 (MVP — Identité visuelle Web & Mobile)
- **Équipe concernée** : Lucas, Joseph, Grégoire, Jawed (`M = 4`)
- **Statut** : Résolu par consensus (`Solar — Orbites`)

---

## 1. Contexte & Origine du conflit

Au démarrage du Milestone 2 (MVP), l'équipe devait arrêter une **charte graphique unifiée** pour les clients **Web** et **Mobile** afin de garantir une identité visuelle cohérente et un socle de design tokens partagé.

Plus tôt dans la journée du **01/12/2026**, l'équipe est restée **bloquée pendant 2 heures** en discussion sans parvenir à se mettre d'accord ni sur le **thème général** ni sur la **Direction Artistique (DA)** à adopter. Pour sortir de ce débat théorique improductif, il a été décidé de matérialiser les différentes visions sous forme de 3 ébauches visuelles concrètes, publiées à **17:25** dans un document commun (`chartes-AREA.pdf`, décliné dans `doc/mobile/brand/`) :
1. **Mercure** ([`corporate_identity_mercury.pdf`](../mobile/brand/corporate_identity_mercury.pdf))
2. **Gizeh** ([`corporate_identity_gizeh.pdf`](../mobile/brand/corporate_identity_gizeh.pdf))
3. **Vinland** ([`corporate_identity_vinland.pdf`](../mobile/brand/corporate_identity_vinland.pdf))

---

## 2. Chronologie de l'impasse (01/12/2026)

### Étape 1 — Premier sondage interne : égalité parfaite (2 vs 2)
Le vote interne sur les 3 ébauches (`4 votes`) aboutit à une situation de blocage exact :
- **Mercure** : 2 votes (**50 %**)
- **Gizeh** : 2 votes (**50 %**)
- **Vinland** : 0 vote (**0 %**)

![Premier sondage interne — égalité 2 contre 2](./evidence/conflit-charte-sondage-interne.png)

### Étape 2 — Explication des positions sur Discord (`17:30 – 17:36`)
Les échanges qui suivent mettent en lumière des attentes divergentes au sein de l'équipe :
- Un vote « par défaut » pour **Mercure** alors que la piste **Vinland** restait initialement souhaitée mais jugée insuffisamment aboutie dans l'ébauche.
- Une préférence argumentée pour **Gizeh** basée sur la cohérence thématique et l'identité visuelle proposée.
- Le constat partagé d'une impasse à **2 contre 2**, amenant l'équipe à décider collectivement de solliciter un **avis externe neutre** pour départager les propositions.

![Discussion Discord constatant le blocage 2-2 et décidant du vote externe](./evidence/conflit-charte-discussion-2-2.jpg)

### Étape 3 — Sondage externe d'arbitrage (`17:43`)
Pour éviter un blocage prolongé, l'équipe soumet `chartes-AREA.pdf` à un panel externe (`@LAKAKALAND`) en interdisant explicitement aux membres de l'équipe (`@Les neuilles OG`) de voter afin de préserver l'objectivité du résultat.

Résultat sur **7 votes** :
- **Mercure** : **3 votes (43 %)**
- **Gizeh** : 2 votes (29 %)
- **Vinland** : 2 votes (29 %)

![Sondage externe d'arbitrage — 7 votes](./evidence/conflit-charte-sondage-externe.png)

**Constat après arbitrage** : Bien que **Mercure** arrive en tête du vote externe, le résultat reste serré (43 % contre 29 % / 29 %) et aucune des trois ébauches initiales ne suscite une adhésion franche de l'ensemble de l'équipe. Imposer un choix à la marge risquait de créer une friction durable sur l'intégration front-end (Web & Mobile).

---

## 3. Stratégie de résolution & Pivot créatif (02/12/2026)

Plutôt que de forcer l'adoption d'une ébauche qui divisait, l'équipe a appliqué une approche **intégrative** :
1. **Conserver ce qui faisait consensus dans Mercure** : l'univers spatial, la sobriété et le contraste élevé.
2. **Itérer vers une nouvelle Direction Artistique dédiée — `Solar`**, déclinée en 3 variantes concrètes :
   - **Orbites (bleu)** ([`corporate_identity_solar_orbites.pdf`](../mobile/brand/corporate_identity_solar_orbites.pdf))
   - **Strates (marron)** ([`corporate_identity_solar_strates.pdf`](../mobile/brand/corporate_identity_solar_strates.pdf))
   - **Eclipse (violet)** ([`corporate_identity_solar_eclipse.pdf`](../mobile/brand/corporate_identity_solar_eclipse.pdf))

### Second sondage interne et ralliement au consensus (`15:09 – 15:16`)
Un nouveau vote interne est organisé dans `#général` sur les 3 déclinaisons **Solar** (`4 votes`) :
- **Orbites (bleu)** : **3 votes (75 %)**
- **Eclipse (violet)** : **1 vote (25 %)**
- **Strates (marron)** : **0 vote (0 %)**

À **15:15**, le membre ayant voté pour *Eclipse* (`jeantrain`) valide explicitement le choix majoritaire (*« J' préfere eclipse mais orbite ca me va »*), actant une résolution apaisée par **consentement unanime** (« disagree and commit »).

![Vote final sur la DA Solar — Orbites retenue à 75 % et ralliement](./evidence/conflit-charte-resolution-solar.png)

---

## 4. Décision retenue & Compromis intégratif

- **Charte finale adoptée** : **Solar — Orbites**
  - Livrable Mobile : [`doc/mobile/brand/corporate_identity_solar_final.pdf`](../mobile/brand/corporate_identity_solar_final.pdf)
  - Livrable Web : [`doc/web/brand/charte-identite-solar-web.md`](../web/brand/charte-identite-solar-web.md) (palette `#A8C8FF` / `#234B89`, modes Dark/Light, palette daltonien-safe, conformité WCAG 2.1 AA).
- **Compromis technique (« Win-Win »)** : la variante **Eclipse** n'a pas été abandonnée ; elle a été intégrée comme **preset configurable** (`eclipse`) du soleil WebGL 3D sur la page d'accueil Web (`sunPresets.ts`), aux côtés de `classic`, `blueGiant` et `redDwarf`.

---

## 5. Protocole de gestion de conflit formalisé pour le projet

Cet épisode a permis d'établir une procédure simple en 4 étapes en cas de désaccord technique ou créatif au sein de l'équipe :

| Étape | Action | Objectif |
|---|---|---|
| **1. Matérialiser** | Produire des artefacts comparables (PDF, maquette, POC chiffré) | Éviter les débats abstraits ou purement subjectifs |
| **2. Mesurer** | Organiser un vote interne court et tracé | Objectiver la répartition des avis |
| **3. Débloquer** | En cas d'égalité (2–2), solliciter un **regard externe neutre** ou **itérer sur une synthèse** | Sortir de l'impasse sans passage en force |
| **4. Valider le consentement** | S'assurer que la minorité accepte la décision (et intégrer ses éléments compatibles) | Garantir l'adhésion de toute l'équipe sur l'implémentation |
