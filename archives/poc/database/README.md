# POC Persistence & Storage (AREA Tek3)

This folder contains the Proof of Concept (**POC**) evaluating three database options for the AREA application server:

1. **PostgreSQL** (Relational + `JSONB`)
2. **MySQL 8** (Relational + `JSON` + generated virtual column)
3. **MongoDB** (NoSQL Document)
4. **SQLite** (Embedded)

Each POC validates the core AREA persistence requirements:
- **Users, OIDC & OAuth2 Delegated Tokens**: Referential integrity and account deletion (`SEC-GDPR`).
- **Encryption at Rest (`SEC-CRYPTO`)**: Server-side AES-256-GCM (AEAD) encryption of OAuth2 tokens before storage, with tamper detection.
- **Flexible Workflow Definitions**: Storing trigger, linear reactions, condition node, and branches.
- **Execution Logs (`SYS-OBS`)**: Append-only workflow run records.
- **Multi-Worker Concurrency (`ENG-ASYNC`)**: Behavior under concurrent worker writes.

---

## Comparison Summary

| Criterion | Option 1: PostgreSQL (Relational + JSONB) | Option 2: MongoDB (NoSQL Document) | Option 3: SQLite (Embedded) |
|---|---|---|---|
| **Performance & Scalability** | Strong indexing (B-tree + GIN on JSONB); handles multi-worker concurrency cleanly. | Strong on high-volume JSON/log ingestion. | Limited concurrent writes (file-level locking); not suited for multi-worker `ENG-ASYNC`. |
| **Security & Encryption at Rest** | Fine-grained roles, TLS, ideal for storing server-side AEAD-encrypted tokens (`SEC-CRYPTO`). | TLS + roles; requires strict query sanitization against NoSQL injection. | No network/role access control; single local file. |
| **Integrity & Migrations** | Strict ACID constraints (`Users <-> OIDC <-> Tokens`), flexible `JSONB` for workflows, mature migrations. | Schema-less (flexible for nodes, heavier to enforce cross-collection integrity and transactions). | ACID, but limited `ALTER TABLE` migrations and less expressive JSON indexing than PostgreSQL. |
| **Velocity & Learning Curve** | Industry standard; strong tooling in Go (`pgx`) and TypeScript (`Prisma` / `TypeORM`). | Fast initial prototyping; requires discipline on relations. | Zero config at startup, but blocks as soon as a separate worker container is added. |
| **Ecosystem & Backups** | Official Docker image; simple `pg_dump` / `pg_restore` (`SYS-BACKUP`). | Official Docker image; `mongodump` / `mongorestore`. | Hot file-copy backups are risky without lock / online backup API. |

**Conclusion**: **PostgreSQL** is the recommended choice for AREA, combining strict ACID integrity for auth/tokens with `JSONB` flexibility for workflow graphs and safe multi-worker concurrency.

---

## Architecture

```text
poc/database/
├── crypto/                     # Shared AES-256-GCM AEAD token encryption (SEC-CRYPTO)
│   ├── aead.go
│   └── aead_test.go
├── postgres/                   # Option 1: PostgreSQL + JSONB + pgx
│   ├── 001_init.sql
│   ├── store.go
│   └── store_test.go
├── mysql/                      # Option 2: MySQL 8 + InnoDB + JSON
│   ├── 001_init.sql
│   ├── store.go
│   ├── store_test.go
│   └── bench_test.go
├── mongodb/                    # Option 3: MongoDB + BSON + mongo-driver
│   ├── store.go
│   └── store_test.go
├── sqlite/                     # Option 3: SQLite embedded + concurrency benchmark
│   ├── 001_init.sql
│   ├── store.go
│   └── store_test.go
├── docker-compose.yml          # PostgreSQL 17 + MongoDB 8 for live integration tests
├── go.mod
└── README.md
```

---

## Quick Start

### 1. Run standalone tests (Crypto AEAD + SQLite POC)
SQLite runs embedded in pure Go without Docker:
```bash
cd poc/database
go test ./... -v
```

### 2. Run live integration tests for PostgreSQL & MongoDB
Start the database containers:
```bash
cd poc/database
docker compose up -d
```
Then run the full test suite with connection strings:
```bash
POSTGRES_DSN="postgres://area:area_poc_password@localhost:5432/area_poc?sslmode=disable" \
MYSQL_DSN="area:area_poc_password@tcp(127.0.0.1:3306)/area_poc" \
MONGO_URI="mongodb://area:area_poc_password@localhost:27017" \
go test ./... -v
```
