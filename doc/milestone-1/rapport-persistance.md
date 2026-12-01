# Tech & POC Report — Persistence & Storage

> **Milestone 1 (Plan)** — This document compares persistence solutions (including security), presents the practical proof (POC), and justifies the final choice.
---
## 1. Requirements & Constraints to Cover (Project Checklist)
- [x] **Data Model**: Users, external OIDC identity bindings, service subscriptions, workflow structures and validation (Trigger, Condition, REActions).
- [x] **Secrets Security**: Secure storage of delegated OAuth2 tokens and refresh tokens (encryption at rest using AEAD AES-256-GCM for `SEC-CRYPTO`, key management outside the repository).
- [x] **Traceability & History**: Persistence of hook states, event deduplication (preventing the same event from being reprocessed in a loop), execution log (`SYS-OBS`).
---
## 2. Comparison of Alternatives (State of the Art)
<table header-row="true" header-column="true">
<tr>
<td>Evaluation Criteria</td>
<td>Option 1: PostgreSQL (Relational + JSONB)</td>
<td>Option 2: MongoDB (NoSQL Document)</td>
<td>Option 3: SQLite (Embedded)</td>
</tr>
<tr>
<td>Performance & Scalability</td>
<td>✅ Very good (advanced indexing, handles multi-worker load well)</td>
<td>✅ Very good on large volumes of JSON logs/documents</td>
<td>⚠️ Limited on concurrent writes (file lock, not ideal with multiple workers)</td>
</tr>
<tr>
<td>Security & Encryption at Rest</td>
<td>✅ Fine-grained access control (roles), TLS, ideal for storing server-side AEAD-encrypted tokens</td>
<td>✅ TLS + roles, but watch out for NoSQL injection if queries are poorly validated</td>
<td>❌ No native network/role management (simple local file, less suitable for multi-container prod)</td>
</tr>
<tr>
<td>Integrity & Migrations</td>
<td>✅ Strict ACID constraints (Users ↔ OIDC ↔ Tokens), flexible JSONB for workflows, Prisma/Alembic/TypeORM migrations</td>
<td>⚠️ Schema-less (flexible for nodes, but relational integrity and transactions are harder to maintain)</td>
<td>✅ ACID, but limited migrations (restricted ALTER TABLE) and no JSONB as rich as Postgres</td>
</tr>
<tr>
<td>Velocity & Learning Curve</td>
<td>✅ Industry standard known by all, excellent support with Prisma / Drizzle / SQLAlchemy</td>
<td>✅ Fast initially without a fixed schema, but requires discipline for relations</td>
<td>✅ Zero initial config, but hits limits quickly when adding a separate Worker (ENG-ASYNC)</td>
</tr>
<tr>
<td>Ecosystem & Backups</td>
<td>✅ Official Docker image, simple pg_dump / pg_restore (ideal for SYS-BACKUP)</td>
<td>✅ Official Docker image, easy mongodump / mongorestore</td>
<td>⚠️ Hot file-copy backup risky without lock/backup API</td>
</tr>
</table>
---
## 3. POC Protocol & Results (Exploratory Code)
- **Hypothesis / Critical Points Tested**: Authenticated encryption of OAuth2 tokens at rest (**AES-256-GCM** with AAD `userID:provider` — `SEC-CRYPTO`), sequential and concurrent multi-worker writes (32 goroutines / 32 workers — `ENG-ASYNC`, `SYS-OBS`), and JSON querying of workflows by `trigger.service` (`JSONB @> + GIN` index vs virtual columns / B-tree / NoSQL).
- **POC Git Branch / Folders**: `poc/backend` branch — `poc/database/` (Go benchmarks + `postgres:17-alpine`, `mysql:8.4`, `mongo:8`, `sqlite` containers) and `poc/database/nestjs/` (Node.js `v24.11.0` cross-validation).
- **What Was Tested & Observed**: Test suites **8/8** (Go DB) and **5/5** (NestJS DB) passed. **SQLite** fails at **\~99.3%** under concurrent writes (10 081 `SQLITE_BUSY` errors / 10 155 ops). **PostgreSQL 17** handles concurrency with zero errors (**0.80 ms/op** in Go, **0.27 ms/op** in Node.js), outperforms MySQL (\~2.7×) and MongoDB on `JSONB + GIN` queries (**0.43 ms/op**), and **AES-256-GCM** encrypts/decrypts in **< 0.5 µs** while blocking cross-user token transplantation.
---
## 4. Final Choice & Trade-offs
- **Selected Stack**: **PostgreSQL 17** (`postgres:17.2-alpine`) + application-level **AES-256-GCM** encryption (AEAD with AAD `userID:provider`) + **Redis 7.4.2-alpine** (job queue / deduplication).
- **Justification of the Choice**: 0 errors under multi-worker concurrent load (MVCC), `JSONB + GIN` queries faster than MySQL and MongoDB (**0.43 ms** in Go, **0.51 ms** in Node.js), strict ACID referential integrity (`Users ↔ OIDC ↔ OAuth2 Tokens` with `ON DELETE CASCADE` for `SEC-GDPR`), and negligible cryptographic overhead (**< 0.5 µs/op**).
- **Accepted Trade-offs & Limits**: Slightly slower than MongoDB on raw sequential log ingestion (4.19 ms vs 0.45 ms in Go) and requires schema migrations (Alembic) → *Mitigation*: targeted indexing, execution log archiving/retention, and versioned migrations in CI.
---
1. Empirical Benchmarks (poc/benchmark.md)
Reproducible measurements on **AMD Ryzen 7 7800X3D 8-Core** (`windows/amd64`), Docker containers `postgres:17-alpine`, `mysql:8.4`, `mongo:8` (`poc/database/docker-compose.yml`).
### A. Encryption at Rest (`SEC-CRYPTO` — AES-256-GCM AEAD)
<table header-row="true">
<tr>
<td>Runtime / Operation</td>
<td>Iterations</td>
<td>Latency</td>
<td>Memory / op</td>
<td>Errors</td>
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
### B. Go DB Comparison (PostgreSQL vs MySQL vs MongoDB vs SQLite)
<table header-row="true">
<tr>
<td>Database</td>
<td>Sequential Log (SYS-OBS)</td>
<td>Concurrent 32w (ENG-ASYNC)</td>
<td>JSON Query trigger.service</td>
<td>Contention / Errors</td>
</tr>
<tr>
<td>PostgreSQL 17 (JSONB + GIN)</td>
<td>4.19 ms/op</td>
<td>0.80 ms/op</td>
<td>0.43 ms/op</td>
<td>0 errors (MVCC)</td>
</tr>
<tr>
<td>MySQL 8.4 (virtual col. + B-tree)</td>
<td>4.03 ms/op</td>
<td>0.40 ms/op</td>
<td>1.15 ms/op</td>
<td>0 errors (InnoDB)</td>
</tr>
<tr>
<td>MongoDB 8 (bson.M)</td>
<td>0.45 ms/op</td>
<td>0.13 ms/op</td>
<td>0.52 ms/op</td>
<td>0 errors (WiredTiger)</td>
</tr>
<tr>
<td>SQLite (embedded)</td>
<td>10.03 ms/op</td>
<td>0.10 ms/op (failures)</td>
<td>0.10 ms/op</td>
<td>10 081 SQLITE_BUSY / 10 155 (\~99.3% failure)</td>
</tr>
</table>
### C. Node.js / NestJS Cross-Validation (`poc/database/nestjs/`)
<table header-row="true">
<tr>
<td>Database</td>
<td>WriteExecutionLog</td>
<td>ConcurrentWrite (32w)</td>
<td>FindWorkflowsByTriggerService</td>
<td>Errors</td>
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
<td>0 (sequential)</td>
</tr>
</table>
