# Tech & POC Report — Persistence & Storage

> **Milestone 1 (Plan)** — This document compares persistence solutions (including security), presents the practical proof (POC), and justifies the final choice.
---
## 1. Requirements & Constraints to Cover (Project Checklist)
- [x] **Data Model**: Users, external OIDC identity bindings, service subscriptions, workflow structures and validation (Trigger, Condition, REActions).
- [x] **Secrets Security**: Secure storage of delegated OAuth2 tokens and refresh tokens (encryption at rest using AEAD AES-256-GCM for `SEC-CRYPTO`, key management outside the repository).
- [x] **Traceability & History**: Persistence of hook states, event deduplication (preventing the same event from being reprocessed in a loop), execution log (`SYS-OBS`).
---
## 2. Comparison of Alternatives (State of the Art)

| Evaluation Criteria | Option 1: PostgreSQL (Relational + JSONB) | Option 2: MongoDB (NoSQL Document) | Option 3: SQLite (Embedded) |
|---|---|---|---|
| Performance & Scalability | ✅ Very good (advanced indexing, handles multi-worker load well) | ✅ Very good on large volumes of JSON logs/documents | ⚠️ Limited on concurrent writes (file lock, not ideal with multiple workers) |
| Security & Encryption at Rest | ✅ Fine-grained access control (roles), TLS, ideal for storing server-side AEAD-encrypted tokens | ✅ TLS + roles, but watch out for NoSQL injection if queries are poorly validated | ❌ No native network/role management (simple local file, less suitable for multi-container prod) |
| Integrity & Migrations | ✅ Strict ACID constraints (Users ↔ OIDC ↔ Tokens), flexible JSONB for workflows, Prisma/Alembic/TypeORM migrations | ⚠️ Schema-less (flexible for nodes, but relational integrity and transactions are harder to maintain) | ✅ ACID, but limited migrations (restricted ALTER TABLE) and no JSONB as rich as Postgres |
| Velocity & Learning Curve | ✅ Industry standard known by all, excellent support with Prisma / Drizzle / SQLAlchemy | ✅ Fast initially without a fixed schema, but requires discipline for relations | ✅ Zero initial config, but hits limits quickly when adding a separate Worker (ENG-ASYNC) |
| Ecosystem & Backups | ✅ Official Docker image, simple pg_dump / pg_restore (ideal for SYS-BACKUP) | ✅ Official Docker image, easy mongodump / mongorestore | ⚠️ Hot file-copy backup risky without lock/backup API |

---
## 3. POC Protocol & Results (Exploratory Code)
- **Hypothesis / Critical Points Tested**: Authenticated encryption of OAuth2 tokens at rest (**AES-256-GCM** with AAD `userID:provider` — `SEC-CRYPTO`), sequential and concurrent multi-worker writes (32 goroutines / 32 workers — `ENG-ASYNC`, `SYS-OBS`), and JSON querying of workflows by `trigger.service` (`JSONB @> + GIN` index vs virtual columns / B-tree / NoSQL).
- **POC Git Branch / Folders**: `poc/backend` branch — `archives/poc/database/` (Go benchmarks + `postgres:17-alpine`, `mysql:8.4`, `mongo:8`, `sqlite` containers) and `archives/poc/database/nestjs/` (Node.js `v24.11.0` cross-validation).
- **What Was Tested & Observed**: Test suites **8/8** (Go DB) and **5/5** (NestJS DB) passed. **SQLite** fails at **\~99.3%** under concurrent writes (10 081 `SQLITE_BUSY` errors / 10 155 ops). **PostgreSQL 17** handles concurrency with zero errors (**0.80 ms/op** in Go, **0.27 ms/op** in Node.js), outperforms MySQL (\~2.7×) and MongoDB on `JSONB + GIN` queries (**0.43 ms/op**), and **AES-256-GCM** encrypts/decrypts in **< 0.5 µs** while blocking cross-user token transplantation.
---
## 4. Final Choice & Trade-offs
- **Selected Stack**: **PostgreSQL 17** (`postgres:17.2-alpine`) + application-level **AES-256-GCM** encryption (AEAD with AAD `userID:provider`) + **Redis 7.4.2-alpine** (job queue / deduplication).
- **Justification of the Choice**: 0 errors under multi-worker concurrent load (MVCC), `JSONB + GIN` queries faster than MySQL and MongoDB (**0.43 ms** in Go, **0.51 ms** in Node.js), strict ACID referential integrity (`Users ↔ OIDC ↔ OAuth2 Tokens` with `ON DELETE CASCADE` for `SEC-GDPR`), and negligible cryptographic overhead (**< 0.5 µs/op**).
- **Accepted Trade-offs & Limits**: Slightly slower than MongoDB on raw sequential log ingestion (4.19 ms vs 0.45 ms in Go) and requires schema migrations (Alembic) → *Mitigation*: targeted indexing, execution log archiving/retention, and versioned migrations in CI.
---
1. Empirical Benchmarks (`archives/poc/benchmark.md`)
Reproducible measurements on **AMD Ryzen 7 7800X3D 8-Core** (`windows/amd64`), Docker containers `postgres:17-alpine`, `mysql:8.4`, `mongo:8` (`archives/poc/database/docker-compose.yml`).
### A. Encryption at Rest (`SEC-CRYPTO` — AES-256-GCM AEAD)

| Runtime / Operation | Iterations | Latency | Memory / op | Errors |
|---|---|---|---|---|
| Go — BenchmarkTokenCipher_Encrypt | 4 030 528 | 295.8 ns/op (\~0.30 µs) | 384 B/op (6 allocs) | 0 |
| Go — BenchmarkTokenCipher_Decrypt | 6 231 538 | 192.3 ns/op (\~0.19 µs) | 192 B/op (4 allocs) | 0 |
| Node.js — Crypto_AES256GCM_Encrypt | 10 000 | 0.0080 ms/op | — | 0 |
| Node.js — Crypto_AES256GCM_Decrypt | 10 000 | 0.0046 ms/op | — | 0 |

### B. Go DB Comparison (PostgreSQL vs MySQL vs MongoDB vs SQLite)

| Database | Sequential Log (SYS-OBS) | Concurrent 32w (ENG-ASYNC) | JSON Query trigger.service | Contention / Errors |
|---|---|---|---|---|
| PostgreSQL 17 (JSONB + GIN) | 4.19 ms/op | 0.80 ms/op | 0.43 ms/op | 0 errors (MVCC) |
| MySQL 8.4 (virtual col. + B-tree) | 4.03 ms/op | 0.40 ms/op | 1.15 ms/op | 0 errors (InnoDB) |
| MongoDB 8 (bson.M) | 0.45 ms/op | 0.13 ms/op | 0.52 ms/op | 0 errors (WiredTiger) |
| SQLite (embedded) | 10.03 ms/op | 0.10 ms/op (failures) | 0.10 ms/op | 10 081 SQLITE_BUSY / 10 155 (\~99.3% failure) |

### C. Node.js / NestJS Cross-Validation (`archives/poc/database/nestjs/`)

| Database | WriteExecutionLog | ConcurrentWrite (32w) | FindWorkflowsByTriggerService | Errors |
|---|---|---|---|---|
| PostgreSQL 17 | 1.2849 ms/op | 0.2717 ms/op | 0.5132 ms/op | 0 |
| MySQL 8.4 | 3.5457 ms/op | 0.4585 ms/op | 0.7837 ms/op | 0 |
| MongoDB 8 | 0.6232 ms/op | 0.3100 ms/op | 0.6123 ms/op | 0 |
| SQLite (node:sqlite) | 2.6081 ms/op | — | 0.0472 ms/op | 0 (sequential) |

