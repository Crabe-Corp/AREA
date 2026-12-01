# Dossier Security Evidence (SEC-*)

# 🛡️ Dossier Security Evidence (SEC-\*)
> **Principe de défense** : *Le travail de sécurité doit être démontré, pas seulement décrit.* L'évaluateur peut choisir n'importe quelle affirmation de ce dossier et demander une reproduction **en direct**. Une affirmation non reproductible n'est pas validée.
> ⚠️ **Interdiction absolue** d'inclure de vrais credentials, tokens ou données personnelles dans les preuves.
---
## 📋 Template d'Entrée de Preuve (À dupliquer par feature `SEC-*`)
### 🔐 Feature : `SEC-...` — [Nom de la feature]
- **Security claim** : *[Affirmation de sécurité démontrée]*
- **Responsable** : *[Membre]*
#### 1. Attack Scenario
- **Attaquant & point de départ** : *[Ce qu'il peut faire, d'où il part]*
- **Cible / actif à risque** : *[Données, tokens, service interne...]*
- **Action effectuée** : *[Requête, payload, boucle d'attaque...]*
- **Impact attendu sans protection** : *[Ce qui se passerait si la défense n'existait pas]*
#### 2. Reproduction
```bash
# Commande, requête curl, script ou cas de test le plus court possible
# (sans configuration manuelle non documentée)
```
#### 3. Observed Evidence (Avant / Sans protection)
- *[Réponse HTTP, résultat de test, log sanitizé, trace ou capture prouvant que le scénario a été exercé]*
#### 4. Protection
- *[Mécanisme exact qui bloque, limite ou détecte l'attaque, et emplacement précis dans le code/infra]*
#### 5. Verification (Contre le produit protégé)
- *[Re-exécution du scénario d'attaque + résultat observable permettant de distinguer une attaque bloquée d'un scénario jamais exécuté]*
#### 6. Limits & Residual Risks
- *[Ce que la protection ne couvre PAS, hypothèses et risques résiduels connus]*
