# Rapport Techno & POC — Persistance & Stockage

> **Milestone 1 (Plan)** — Ce document compare les solutions de persistance (sécurité incluse), présente la preuve pratique (POC) et justifie le choix final.
---
## 1. Besoins & Contraintes à Couvrir (Checklist Sujet)
- [x] \*\*Modèle de données\*\* : Utilisateurs, liaisons d'identités externes OIDC, abonnements aux services, structures et validation des workflows (Trigger, Condition, REActions).
- [x] \*\*Sécurité des secrets\*\* : Stockage sécurisé des tokens et refresh tokens OAuth2 délégués (chiffrement au repos AEAD AES-256-GCM pour \`SEC-CRYPTO\`, gestion des clés hors repo).
- [x] \*\*Traçabilité & Historique\*\* : Persistance des états de hooks, déduplication des événements (éviter de retraiter le même événement en boucle), journal d'exécution (\`SYS-OBS\`).
---
## 2. Comparatif des Alternatives (État de l'art)
<table header-row="true" header-column="true">
<tr>
<td>Critères d'Évaluation</td>
<td>Option 1 : PostgreSQL (Relationnel + JSONB)</td>
<td>Option 2 : MongoDB (NoSQL Document)</td>
<td>Option 3 : SQLite (Embarqué)</td>
</tr>
<tr>
<td>Performance & Scalabilité</td>
<td>✅ Très bonne (indexation avancée, supporte bien la charge multi-workers)</td>
<td>✅ Très bonne sur gros volumes de logs/documents JSON</td>
<td>⚠️ Limitée en écriture concurrente (verrou fichier, pas idéal avec plusieurs workers)</td>
</tr>
<tr>
<td>Sécurité & Chiffrement au repos</td>
<td>✅ Contrôle d'accès fin (rôles), TLS, idéal pour stocker des tokens chiffrés AEAD côté serveur</td>
<td>✅ TLS + rôles, mais attention aux injections NoSQL si requêtes mal validées</td>
<td>❌ Pas de gestion réseau/rôles natifs (simple fichier local, moins adapté en prod multi-conteneurs)</td>
</tr>
<tr>
<td>Intégrité & Migrations</td>
<td>✅ Contraintes ACID strictes (Users ↔ OIDC ↔ Tokens), JSONB flexible pour les workflows, migrations Prisma/Alembic/TypeORM</td>
<td>⚠️ Schéma libre (flexible pour les nœuds, mais intégrité relationnelle et transactions plus lourdes à maintenir)</td>
<td>✅ ACID, mais migrations limitées (ALTER TABLE restreint) et pas de JSONB aussi riche que Postgres</td>
</tr>
<tr>
<td>Vélocité & Courbe d'apprentissage</td>
<td>✅ Standard connu de tous, excellent support avec Prisma / Drizzle / SQLAlchemy</td>
<td>✅ Rapide au début sans schéma fixe, mais demande de la rigueur sur les relations</td>
<td>✅ Zéro config au démarrage, mais bloque vite si on ajoute un Worker séparé (ENG-ASYNC)</td>
</tr>
<tr>
<td>Écosystème & Backups</td>
<td>✅ Image Docker officielle, pg_dump / pg_restore simples (parfait pour SYS-BACKUP)</td>
<td>✅ Image Docker officielle, mongodump / mongorestore faciles</td>
<td>⚠️ Backup par copie de fichier risqué à chaud sans lock/API backup</td>
</tr>
</table>
---
## 3. Protocole & Résultats du POC (Code exploratoire)
- \*\*Hypothèse / Points critiques testés\*\* : Chiffrement authentifié des tokens OAuth2 au repos (\*\*AES-256-GCM\*\* avec AAD \`userID:provider\` — \`SEC-CRYPTO\`), écriture séquentielle et concurrente multi-workers (32 goroutines / 32 workers — \`ENG-ASYNC\`, \`SYS-OBS\`), et requêtage JSON des workflows par \`trigger.service\` (index \`JSONB @\> + GIN\` vs colonnes virtuelles / B-tree / NoSQL).
- \*\*Branche / Dossiers Git du POC\*\* : branche \`poc/backend\` — \`poc/database/\` (benchmarks Go + conteneurs \`postgres:17-alpine\`, \`mysql:8.4\`, \`mongo:8\`, \`sqlite\`) et \`poc/database/nestjs/\` (validation croisée Node.js \`v24.11.0\`).
- \*\*Ce qui a été testé & observé\*\* : Suites de tests \*\*8/8\*\* (Go DB) et \*\*5/5\*\* (NestJS DB) passées. \*\*SQLite\*\* échoue à \*\*\~99,3 %\*\* en écriture concurrente (10 081 erreurs \`SQLITE_BUSY\` / 10 155 ops). \*\*PostgreSQL 17\*\* gère la concurrence sans aucune erreur (\*\*0,80 ms/op\*\* en Go, \*\*0,27 ms/op\*\* en Node.js), surpasse MySQL (\~2,7×) et MongoDB sur les requêtes \`JSONB + GIN\` (\*\*0,43 ms/op\*\*), et \*\*AES-256-GCM\*\* chiffre/déchiffre en \*\*\< 0,5 µs\*\* tout en bloquant la transplantation de tokens entre utilisateurs.
---
## 4. Choix Final & Compromis (Trade-offs)
- \*\*Stack retenue\*\* : \*\*PostgreSQL 17\*\* (\`postgres:17.2-alpine\`) + chiffrement applicatif \*\*AES-256-GCM\*\* (AEAD avec AAD \`userID:provider\`) + \*\*Redis 7.4.2-alpine\*\* (file de jobs / déduplication).
- \*\*Justification du choix\*\* : 0 erreur sous charge concurrente multi-workers (MVCC), requêtes \`JSONB + GIN\` plus rapides que MySQL et MongoDB (\*\*0,43 ms\*\* en Go, \*\*0,51 ms\*\* en Node.js), intégrité référentielle ACID stricte (\`Users ↔ OIDC ↔ OAuth2 Tokens\` avec \`ON DELETE CASCADE\` pour \`SEC-GDPR\`), et surcoût cryptographique négligeable (\*\*\< 0,5 µs/op\*\*).
- \*\*Compromis & Limites acceptées\*\* : Légèrement plus lent que MongoDB sur l'ingestion brute de logs séquentiels (4,19 ms vs 0,45 ms en Go) et nécessite des migrations de schéma (Alembic) → \*Mitigation\* : indexation ciblée, archivage/rétention des logs d'exécution, et migrations versionnées en CI.
---
1. Benchmarks Empiriques (poc/benchmark.md)
Mesures reproductibles sur **AMD Ryzen 7 7800X3D 8-Core** (`windows/amd64`), conteneurs Docker `postgres:17-alpine`, `mysql:8.4`, `mongo:8` (`poc/database/docker-compose.yml`).
### A. Chiffrement au repos (`SEC-CRYPTO` — AES-256-GCM AEAD)
<table header-row="true">
<tr>
<td>Runtime / Opération</td>
<td>Itérations</td>
<td>Latence</td>
<td>Mémoire / op</td>
<td>Erreurs</td>
</tr>
<tr>
<td>Go — BenchmarkTokenCipher_Encrypt</td>
<td>4 030 528</td>
<td>295.8 ns/op (\~0.30 µs)</td>
<td>384 B/op (6 allocs)</td>
<td>0</td>
</tr>
<tr>
<td>Go — BenchmarkTokenCipher_Decrypt</td>
<td>6 231 538</td>
<td>192.3 ns/op (\~0.19 µs)</td>
<td>192 B/op (4 allocs)</td>
<td>0</td>
</tr>
<tr>
<td>Node.js — Crypto_AES256GCM_Encrypt</td>
<td>10 000</td>
<td>0.0080 ms/op</td>
<td>—</td>
<td>0</td>
</tr>
<tr>
<td>Node.js — Crypto_AES256GCM_Decrypt</td>
<td>10 000</td>
<td>0.0046 ms/op</td>
<td>—</td>
<td>0</td>
</tr>
</table>
### B. Comparatif BDD Go (PostgreSQL vs MySQL vs MongoDB vs SQLite)
<table header-row="true">
<tr>
<td>Base de données</td>
<td>Log séquentiel (SYS-OBS)</td>
<td>Concurrent 32w (ENG-ASYNC)</td>
<td>Requête JSON trigger.service</td>
<td>Contention / Erreurs</td>
</tr>
<tr>
<td>PostgreSQL 17 (JSONB + GIN)</td>
<td>4.19 ms/op</td>
<td>0.80 ms/op</td>
<td>0.43 ms/op</td>
<td>0 erreur (MVCC)</td>
</tr>
<tr>
<td>MySQL 8.4 (col. virtuelle + B-tree)</td>
<td>4.03 ms/op</td>
<td>0.40 ms/op</td>
<td>1.15 ms/op</td>
<td>0 erreur (InnoDB)</td>
</tr>
<tr>
<td>MongoDB 8 (bson.M)</td>
<td>0.45 ms/op</td>
<td>0.13 ms/op</td>
<td>0.52 ms/op</td>
<td>0 erreur (WiredTiger)</td>
</tr>
<tr>
<td>SQLite (embedded)</td>
<td>10.03 ms/op</td>
<td>0.10 ms/op (échecs)</td>
<td>0.10 ms/op</td>
<td>10 081 SQLITE_BUSY / 10 155 (\~99.3% échec)</td>
</tr>
</table>
### C. Validation croisée Node.js / NestJS (`poc/database/nestjs/`)
<table header-row="true">
<tr>
<td>Base de données</td>
<td>WriteExecutionLog</td>
<td>ConcurrentWrite (32w)</td>
<td>FindWorkflowsByTriggerService</td>
<td>Erreurs</td>
</tr>
<tr>
<td>PostgreSQL 17</td>
<td>1.2849 ms/op</td>
<td>0.2717 ms/op</td>
<td>0.5132 ms/op</td>
<td>0</td>
</tr>
<tr>
<td>MySQL 8.4</td>
<td>3.5457 ms/op</td>
<td>0.4585 ms/op</td>
<td>0.7837 ms/op</td>
<td>0</td>
</tr>
<tr>
<td>MongoDB 8</td>
<td>0.6232 ms/op</td>
<td>0.3100 ms/op</td>
<td>0.6123 ms/op</td>
<td>0</td>
</tr>
<tr>
<td>SQLite (node:sqlite)</td>
<td>2.6081 ms/op</td>
<td>—</td>
<td>0.0472 ms/op</td>
<td>0 (séquentiel)</td>
</tr>
</table>
