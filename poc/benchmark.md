# AREA POC Benchmarks & Empirical Evidence

This document records the reproducible benchmarks and empirical checks executed for the **AREA (Epitech Tek3)** Milestone 1 technology selection reports (Back-end & Persistence).

- **Machine / CPU**: `AMD Ryzen 7 7800X3D 8-Core Processor` (`windows/amd64`)
- **Go Version**: `go1.27.4`
- **Database Containers**: `postgres:17-alpine`, `mysql:8.4`, and `mongo:8` via `poc/database/docker-compose.yml`

---

## 1. Back-end POC (Go / Gin)

Source: `poc/backend/GO/`

### Measured Results (`go test -v "-bench=." -benchmem "-run=NONE" . ./internal/engine`)

| Benchmark | Iterations | Latency (`ns/op`) | Memory (`B/op`) | Allocations (`allocs/op`) |
|---|---:|---:|---:|---:|
| `BenchmarkInterpolator_InterpolateMap` | 436 442 | `2 656 ns/op` (~2.66 us) | `1 120 B/op` | `31 allocs/op` |
| `BenchmarkValidator_Validate` | 222 691 | `5 553 ns/op` (~5.55 us) | `2 397 B/op` | `62 allocs/op` |
| `BenchmarkEngine_Execute4Reactions` | 59 800 | `21 073 ns/op` (~21.1 us) | `11 866 B/op` | `243 allocs/op` |
| `BenchmarkHTTP_About` (`GET /about.json`) | 127 672 | `21 382 ns/op` (~21.4 us) | `9 786 B/op` | `44 allocs/op` |
| `BenchmarkHTTP_ExecuteDemoWorkflow` (`POST /execute`, 4 REActions) | 14 487 | `84 849 ns/op` (~84.8 us) | `28 993 B/op` | `370 allocs/op` |

### Takeaways
- End-to-end HTTP execution of a 4-REAction conditional workflow (JSON binding + structural validation + safe `{{ scope.key }}` interpolation + condition evaluation) takes **~85 microseconds** in memory.
- Unit & integration tests: **11/11 passing** (`go test ./... -v`).

---

## 2. Persistence & Encryption POC (`poc/database/`)

Source: `poc/database/`

### A. Encryption at Rest (`SEC-CRYPTO` — AES-256-GCM AEAD)

Measured with `go test -v "-bench=." -benchmem "-run=NONE" ./crypto`:

| Benchmark | Iterations | Latency (`ns/op`) | Memory (`B/op`) | Allocations (`allocs/op`) |
|---|---:|---:|---:|---:|
| `BenchmarkTokenCipher_Encrypt` | 4 030 528 | `295.8 ns/op` (~0.30 us) | `384 B/op` | `6 allocs/op` |
| `BenchmarkTokenCipher_Decrypt` | 6 231 538 | `192.3 ns/op` (~0.19 us) | `192 B/op` | `4 allocs/op` |

- Authenticated encryption (`AES-256-GCM` with `userID:provider` AAD) adds **< 0.5 microseconds** per token operation while preventing cross-user token transplantation and rejecting 1-byte ciphertext tampering.

### B. Symmetric Database Comparison (PostgreSQL vs MySQL vs MongoDB vs SQLite)

Measured live with `docker compose up -d --wait`:

```powershell
$env:POSTGRES_DSN="postgres://area:area_poc_password@localhost:5432/area_poc?sslmode=disable"
$env:MYSQL_DSN="area:area_poc_password@tcp(127.0.0.1:3306)/area_poc"
$env:MONGO_URI="mongodb://area:area_poc_password@localhost:27017"
go test -v ./crypto ./postgres ./mysql ./mongodb ./sqlite
go test -v "-bench=." -benchmem "-run=NONE" ./postgres ./mysql ./mongodb ./sqlite
```

#### 1. Sequential Log Write (`AppendExecutionLog` — `SYS-OBS`)

| Database | Iterations | Latency | Memory / op | Allocs / op |
|---|---:|---:|---:|---:|
| **PostgreSQL 17** | 346 | `4 191 823 ns/op` (~4.19 ms) | `434 B/op` | `17 allocs/op` |
| **MySQL 8.4** | 301 | `4 029 978 ns/op` (~4.03 ms) | `841 B/op` | `23 allocs/op` |
| **MongoDB 8** | 2 593 | `450 725 ns/op` (~0.45 ms) | `6 555 B/op` | `104 allocs/op` |
| **SQLite (embedded)** | 127 | `10 034 499 ns/op` (~10.03 ms) | `2 497 B/op` | `64 allocs/op` |

#### 2. Concurrent Multi-Worker Writes (`ConcurrentWriteExecutionLog` — `ENG-ASYNC`, 32 goroutines)

| Database | Iterations | Latency | Errors / Contention |
|---|---:|---:|---|
| **PostgreSQL 17** | 1 512 | `803 100 ns/op` (~0.80 ms) | **0 errors** (MVCC) |
| **MySQL 8.4** | 2 644 | `396 434 ns/op` (~0.40 ms) | **0 errors** (InnoDB) |
| **MongoDB 8** | 9 394 | `131 048 ns/op` (~0.13 ms) | **0 errors** (WiredTiger) |
| **SQLite (embedded)** | 10 155 | `102 062 ns/op` | **10 081 `SQLITE_BUSY` errors (~99.3% failure rate)** |

Additionally, `TestSQLite_ConcurrentWriteContention` (8 workers x 10 writes) recorded **71 `SQLITE_BUSY` errors out of 80 writes**.

#### 3. Query Workflow by `trigger.service` (`FindWorkflowsByTriggerService`)

| Database | Mechanism | Iterations | Latency | Memory / op |
|---|---|---:|---:|---:|
| **PostgreSQL 17** | `JSONB @>` + `GIN` index | 2 910 | `428 885 ns/op` (~0.43 ms) | `1 286 B/op` |
| **MySQL 8.4** | Generated virtual column + B-tree index | 1 044 | `1 148 917 ns/op` (~1.15 ms) | `712 B/op` |
| **MongoDB 8** | Typed `bson.M` filter | 2 474 | `519 817 ns/op` (~0.52 ms) | `12 257 B/op` |
| **SQLite (embedded)** | `json_extract` (in-process, no TCP) | 15 730 | `103 822 ns/op` (~0.10 ms) | `1 080 B/op` |

---

## 3. Conclusion for Milestone 1

1. **SQLite is eliminated** for production: while fast for single-process local reads (`0.10 ms`), its file-level write lock fails **~99.3%** of concurrent multi-worker writes (`10 081 busy_errors / 10 155 ops`), blocking `ENG-ASYNC`.
2. **MySQL 8.4** supports ACID and concurrent InnoDB writes (`0.40 ms/op`, 0 errors), but querying nested workflow JSON requires extra generated virtual columns and is **~2.7x slower** (`1.15 ms` vs `0.43 ms`) than PostgreSQL native `JSONB + GIN`.
3. **MongoDB 8** excels at raw log ingestion (`0.13 ms/op` concurrent), but lacks native SQL `ON DELETE CASCADE` referential integrity for `Users <-> OIDC <-> OAuth2 Tokens` (`SEC-GDPR`).
4. **PostgreSQL 17** is the selected database: it handles concurrent multi-worker writes cleanly with **0 errors** (`0.80 ms/op`), outperforms both MongoDB and MySQL on workflow trigger queries (`0.43 ms` via `JSONB` + `GIN`), and guarantees strict ACID integrity for auth and encrypted tokens.

---

## 4. NestJS / Node.js Persistence Benchmarks (`poc/database/nestjs/`)

Source: `poc/database/nestjs/` (`Node.js v24.11.0`, `pg`, `mysql2`, `mongodb`, `node:sqlite`)

Measured with:

```powershell
cd poc/database/nestjs
$env:POSTGRES_DSN="postgres://area:area_poc_password@localhost:5432/area_poc?sslmode=disable"
$env:MYSQL_DSN="mysql://area:area_poc_password@127.0.0.1:3306/area_poc"
$env:MONGO_URI="mongodb://area:area_poc_password@localhost:27017"
npm test
npm run bench
```

| Benchmark | Iterations | Latency | Errors |
|---|---:|---:|---:|
| `Crypto_AES256GCM_Encrypt` | 10 000 | `0.0080 ms/op` | 0 |
| `Crypto_AES256GCM_Decrypt` | 10 000 | `0.0046 ms/op` | 0 |
| **PostgreSQL 17** — `WriteExecutionLog` | 200 | `1.2849 ms/op` | 0 |
| **PostgreSQL 17** — `ConcurrentWrite (32 workers)` | 320 | `0.2717 ms/op` | 0 |
| **PostgreSQL 17** — `FindWorkflowsByTriggerService` | 200 | `0.5132 ms/op` | 0 |
| **MySQL 8.4** — `WriteExecutionLog` | 200 | `3.5457 ms/op` | 0 |
| **MySQL 8.4** — `ConcurrentWrite (32 workers)` | 320 | `0.4585 ms/op` | 0 |
| **MySQL 8.4** — `FindWorkflowsByTriggerService` | 200 | `0.7837 ms/op` | 0 |
| **MongoDB 8** — `WriteExecutionLog` | 200 | `0.6232 ms/op` | 0 |
| **MongoDB 8** — `ConcurrentWrite (32 workers)` | 320 | `0.3100 ms/op` | 0 |
| **MongoDB 8** — `FindWorkflowsByTriggerService` | 200 | `0.6123 ms/op` | 0 |
| **SQLite (`node:sqlite`)** — `WriteExecutionLog` | 200 | `2.6081 ms/op` | 0 |
| **SQLite (`node:sqlite`)** — `FindWorkflowsByTriggerService` | 200 | `0.0472 ms/op` | 0 |

### Cross-Runtime Observation (NestJS vs Go)
- In **Node.js / NestJS** as well, **PostgreSQL 17** leads both concurrent writes (`0.2717 ms/op`, ahead of MongoDB `0.3100 ms/op` and MySQL `0.4585 ms/op`) and workflow trigger queries (`0.5132 ms/op`, ahead of MongoDB `0.6123 ms/op` and MySQL `0.7837 ms/op`).
- `poc/database/nestjs/` Jest suite: **5/5 passing**.

---

## 5. Cross-Language Back-end HTTP Benchmark (Go vs NestJS vs FastAPI)

Live HTTP loopback benchmark (`127.0.0.1`, 30-request warmup, `0` errors across all runs):
- **Go (Gin)**: compiled binary (`area-poc-go.exe`)
- **NestJS (Express)**: compiled `dist/main.js` (`node dist/main.js`)
- **FastAPI (Uvicorn)**: `uvicorn src.main:app --log-level warning`

### A. Sequential (`concurrency = 1`, `1 000` requests)

| Backend | Endpoint | Throughput | Avg | p50 | p95 | p99 |
|---|---|---:|---:|---:|---:|---:|
| **Go (Gin)** | `GET /about.json` | `909.8 req/s` | `1.10 ms` | `0.53 ms` | `3.61 ms` | `10.91 ms` |
| **NestJS (Express)** | `GET /about.json` | `3 166.4 req/s` | `0.32 ms` | `0.00 ms` | `1.00 ms` | `2.30 ms` |
| **FastAPI (Uvicorn)** | `GET /about.json` | `919.1 req/s` | `1.09 ms` | `0.74 ms` | `2.21 ms` | `5.08 ms` |
| **Go (Gin)** | `POST .../execute` (4 REActions) | `1 105.0 req/s` | `0.90 ms` | `0.53 ms` | `2.98 ms` | `6.82 ms` |
| **NestJS (Express)** | `POST .../execute` (4 REActions) | `1 339.9 req/s` | `0.75 ms` | `0.51 ms` | `2.52 ms` | `5.54 ms` |
| **FastAPI (Uvicorn)** | `POST .../execute` (4 REActions) | `727.6 req/s` | `1.37 ms` | `0.89 ms` | `4.52 ms` | `9.03 ms` |

### B. Concurrent (`concurrency = 32`, `2 000` requests)

| Backend | Endpoint | Throughput | Avg | p50 | p95 | p99 |
|---|---|---:|---:|---:|---:|---:|
| **Go (Gin)** | `GET /about.json` | `1 780.0 req/s` | `17.79 ms` | `16.12 ms` | `36.20 ms` | `58.61 ms` |
| **NestJS (Express)** | `GET /about.json` | `5 030.4 req/s` | `6.26 ms` | `5.10 ms` | `12.44 ms` | `28.47 ms` |
| **FastAPI (Uvicorn)** | `GET /about.json` | `865.2 req/s` | `36.85 ms` | `23.67 ms` | `148.96 ms` | `319.53 ms` |
| **Go (Gin)** | `POST .../execute` (4 REActions) | **`4 556.6 req/s`** | **`6.98 ms`** | **`5.43 ms`** | **`15.96 ms`** | **`24.37 ms`** |
| **NestJS (Express)** | `POST .../execute` (4 REActions) | `2 701.3 req/s` | `11.74 ms` | `10.64 ms` | `23.22 ms` | `38.73 ms` |
| **FastAPI (Uvicorn)** | `POST .../execute` (4 REActions) | `1 873.1 req/s` | `17.02 ms` | `16.46 ms` | `22.63 ms` | `26.15 ms` |

### Takeaways
- **Concurrent Workflow Execution (`POST .../execute`)**: **Go (Gin)** leads at **`4 556.6 req/s`** (**~1.7x** NestJS and **~2.4x** FastAPI) with the lowest p50/p95/p99 latencies.
- **Note on `GET /about.json`**: Go used `gin.Default()` (with synchronous stdout `gin.Logger()` enabled per request), whereas NestJS and FastAPI had no per-request stdout logging.
- **All test suites**: Go (`11/11`), NestJS (`12/12`), FastAPI (`15/15`), Go DB (`8/8`), NestJS DB (`5/5`).
