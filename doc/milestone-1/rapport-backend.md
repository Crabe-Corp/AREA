# Tech & POC Report — Back-end (Application Server)

> **Milestone 1 (Plan)** — This document compares server options (including security), presents the practical proof (POC), and justifies the final choice.
---
## 1. Requirements & Constraints to Cover (Project Checklist)
- [x] **OpenAPI v3 Specification**: Full exposure with browsable UI (Swagger `/docs` & `/redoc`, JSON `/openapi.json`), covering all routes and errors. Automated tests verifying spec ↔ implementation conformance.
- [x] **Strict Separation**: Prohibition of full-stack frameworks encompassing UI rendering (pure REST API).
- [x] **Dynamic Discovery**: `/about.json` endpoint exposing Services, Actions, and REActions (identifiers, descriptions, parameters) via a dynamic `ServiceRegistry` without client-side hard-coding.
- [x] **Workflow Engine**: Linear chain, max 1 non-nested condition, 2 terminal branches without merging (`then_reactions` / `else_reactions`), demo ≥ 4 REActions (without hard-coding 4 as a structural max). Structural validation on save (`WorkflowValidator`).
- [x] **Secure Interpolation**: Substitution of `{{ trigger.key }}` / `{{ node_id.key }}` keys only on declared keys, deterministic handling of missing values (`InterpolationError`), **never any user code evaluation** (zero `eval()` / `exec()`, blocking special attributes `__class__` / `__proto__`).
- [ ] **Hooks & Authentication**: Autonomous deduplicated hooks; local auth + **OIDC** SSO + **OAuth2** delegation (lifecycle & refresh tokens) — *planned for Milestone 2 (MVP)*.
---
## 2. Comparison of Alternatives (State of the Art)

| Evaluation Criteria | Option 1: NestJS (TypeScript) | **Option 2: FastAPI (Python) — Selected ✅** | Option 3: Gin (Go) |
|---|---|---|---|
| Performance & Scalability | ✅ Very good (async Node, easy BullMQ + Redis workers) | ✅ Good (async Python `uvicorn`/`uvloop`, Celery/ARQ + Redis workers) | ✅ Excellent (native goroutines, very low HTTP/engine benchmarks) |
| Security & OAuth2 / OIDC Auth | ✅ Mature libs (Passport, Arctic), built-in Guards & Rate-limit | ✅ Solid (Authlib / httpx-oauth, FastAPI dependencies, Pydantic v2) | ⚠️ Lower-level (`x/oauth2`, more boilerplate code to write) |
| OpenAPI Contract / Typing | ✅ Auto Swagger generation via DTO (`@nestjs/swagger`), but decorator boilerplate | ✅ **Native via Pydantic v2** (OpenAPI v3 + Swagger/Redoc included with zero drift) | ❌ Comments + manual generation (`swag init`), risk of spec ↔ code drift |
| Velocity & Learning Curve | ⚠️ Heavy initial architecture (Modules, DI, TS 7 / `ts-jest` friction) | ✅ **Very fast to start**, lightweight syntax, 15 tests in **0.55 s** | ⚠️ More verbose for error handling and JSON typing |
| Ecosystem & Maintenance | ✅ Huge NPM ecosystem, easy ESLint/Jest/npm audit in CI | ✅ Very good SDK/AI ecosystem (`httpx`), Ruff/Pytest/pip-audit in CI | ✅ Single binary, golangci-lint, but fewer official third-party SDKs |

---
## 3. POC Protocol & Results (Exploratory Code)
- **Hypothesis / Critical Points Tested**:
	1. Automatic generation of the **OpenAPI v3** contract (Swagger UI + raw JSON).
	2. **Dynamic discovery** (`/about.json`) powered by a modular registry (`ServiceRegistry`) exposing 5 services (Google, GitHub, Discord, Microsoft, Notion).
	3. **Structural validation on save** (`POST /api/workflows`): mandatory trigger, known services/actions/reactions, unique IDs, max 1 non-nested condition, static verification of `{{ scope.key }}` variables.
	4. **Strict & secure interpolation**: recursive substitution without `eval()`/`exec()`, blocking code injection and special attributes (`__class__`, `__proto__`, `constructor`), deterministic error on missing key.
	5. **Linear & conditional execution engine**: IF/ELSE branching (2 terminal branches without merging) and demo scenario chaining **4 REActions** (Discord + Teams + Google Calendar + Notion).
- **POC Git Branch / Folders**: `poc/backend` branch — 3 POCs built at **functional parity**:
	- `archives/poc/backend/FastAPI` *(Python / FastAPI + Pydantic v2 + Pytest)*
	- `archives/poc/backend/NestJS` *(TypeScript / NestJS 11 + Swagger + Jest)*
	- `archives/poc/backend/GO` *(Go / Gin + Swaggo + benchmarks)*
- **What Was Tested & Observed**:
	- **FastAPI (Python)**: **15/15 automated tests passed in \~0.55 s** (`test_about.py`, `test_interpolator.py`, `test_workflow_engine.py`, `test_workflow_validator.py`, including HTTP E2E tests for `400` rejection on unknown variables and execution of the 4-REAction demo). OpenAPI v3 (`/docs`, `/redoc`, `/openapi.json`) generated natively with zero additional configuration.
	- **NestJS (TypeScript)**: **12/12 Jest tests passed in \~6.6 s** (\~12× slower than Pytest). Heavier boilerplate (`@ApiProperty` decorators, DTOs, Modules) and tooling friction encountered between TypeScript 7 and `ts-jest` (downgrade required to TypeScript `~5.7.3`).
	- **Go (Gin)**: Functional parity achieved + performance benchmarks (`benchmark_http_test.go`, `internal/engine/benchmark_test.go`), but reliance on `swag init` comment annotations confirms the risk of desynchronization between Swagger documentation and actual code.
---
## 4. Final Choice & Trade-offs
- **Selected Stack**: **FastAPI (`>= 0.115`, validated on `0.165.0`) + Python 3 + Pydantic v2 + Uvicorn + Pytest** (with **PostgreSQL `17.2-alpine`** and **Redis `7.4.2-alpine`** pinned in Docker).
- **Justification of the Choice**:
	1. **Native, drift-free OpenAPI v3 contract**: Pydantic v2 combines strict request/response validation (Rust `pydantic-core` engine) with automatic OpenAPI v3 generation, allowing Web and Flutter clients to consume `/openapi.json` directly.
	2. **Productivity & iteration speed**: significantly more concise and readable code than NestJS or Go, immediate learning curve for the team, and a test suite \~12× faster (`0.55 s` vs `6.6 s`).
	3. **Ecosystem suited to AREA requirements**: excellent libraries for API calls (`httpx`), OAuth2/OIDC auth (`Authlib`), asynchronous workers (`Celery`/`ARQ` + Redis), and potential AI features (`AI-NODE`, `AI-GUARD`).
- **Accepted Trade-offs & Limits**:
	1. **No native TypeScript type sharing with the Web client** → *Mitigation*: automatic generation of Web (`openapi-fetch`) and Mobile types/clients from `/openapi.json` validated in CI.
	2. **Less rigid project structure natively than NestJS** → *Mitigation*: strict modular layout already established in the POC (`src/about`, `src/services`, `src/engine`, `src/workflows`) and CI guardrails (`pytest`, `ruff`, `pip-audit` for `SEC-DEPS`).
	3. **Lower raw throughput than Go** → *Mitigation*: asynchronous I/O (`async/await` + `uvicorn`/`uvloop`) and offloading hooks and long-running executions to asynchronous workers via Redis.
---
1. Comparative Benchmarks (Empirical Evidence)
Source: `archives/poc/benchmark.md` — Measurements run on **AMD Ryzen 7 7800X3D 8-Core** (`windows/amd64`, Go `go1.27.4`, Node.js `v24.11.0`, Python/Uvicorn).
### A. Go Back-end Micro-benchmarks (Gin) — In-Memory
Command: `go test -v "-bench=." -benchmem "-run=NONE" . ./internal/engine` (`archives/poc/backend/GO/`).

| Benchmark | Iterations | Latency (ns/op) | Memory (B/op) | Allocations (allocs/op) |
|---|---|---|---|---|
| BenchmarkInterpolator_InterpolateMap | 436 442 | 2 656 ns/op (\~2.66 µs) | 1 120 B/op | 31 allocs/op |
| BenchmarkValidator_Validate | 222 691 | 5 553 ns/op (\~5.55 µs) | 2 397 B/op | 62 allocs/op |
| BenchmarkEngine_Execute4Reactions | 59 800 | 21 073 ns/op (\~21.1 µs) | 11 866 B/op | 243 allocs/op |
| BenchmarkHTTP_About (GET /about.json) | 127 672 | 21 382 ns/op (\~21.4 µs) | 9 786 B/op | 44 allocs/op |
| BenchmarkHTTP_ExecuteDemoWorkflow (POST /execute, 4 REActions) | 14 487 | 84 849 ns/op (\~84.8 µs) | 28 993 B/op | 370 allocs/op |

- Full in-memory HTTP execution of a conditional 4-REAction workflow (JSON binding + structural validation + `{{ scope.key }}` interpolation + condition evaluation) takes **\~85 µs** (`11/11` tests passed).
### B. Cross-Language HTTP Benchmark (Go vs NestJS vs FastAPI)
Live loopback HTTP benchmark (`127.0.0.1`, 30 warmup requests, `0` errors across all runs): **Go (Gin)** compiled binary (`area-poc-go.exe`), **NestJS (Express)** compiled (`node dist/main.js`), **FastAPI (Uvicorn)** (`uvicorn src.main:app --log-level warning`).
**Sequential (`concurrency = 1`, `1 000` requests):**

| Backend | Endpoint | Throughput | Mean | p50 | p95 | p99 |
|---|---|---|---|---|---|---|
| Go (Gin) | GET /about.json | 909.8 req/s | 1.10 ms | 0.53 ms | 3.61 ms | 10.91 ms |
| NestJS (Express) | GET /about.json | 3 166.4 req/s | 0.32 ms | 0.00 ms | 1.00 ms | 2.30 ms |
| FastAPI (Uvicorn) | GET /about.json | 919.1 req/s | 1.09 ms | 0.74 ms | 2.21 ms | 5.08 ms |
| Go (Gin) | POST .../execute (4 REActions) | 1 105.0 req/s | 0.90 ms | 0.53 ms | 2.98 ms | 6.82 ms |
| NestJS (Express) | POST .../execute (4 REActions) | 1 339.9 req/s | 0.75 ms | 0.51 ms | 2.52 ms | 5.54 ms |
| FastAPI (Uvicorn) | POST .../execute (4 REActions) | 727.6 req/s | 1.37 ms | 0.89 ms | 4.52 ms | 9.03 ms |

**Concurrent (`concurrency = 32`, `2 000` requests):**

| Backend | Endpoint | Throughput | Mean | p50 | p95 | p99 |
|---|---|---|---|---|---|---|
| Go (Gin) | GET /about.json | 1 780.0 req/s | 17.79 ms | 16.12 ms | 36.20 ms | 58.61 ms |
| NestJS (Express) | GET /about.json | 5 030.4 req/s | 6.26 ms | 5.10 ms | 12.44 ms | 28.47 ms |
| FastAPI (Uvicorn) | GET /about.json | 865.2 req/s | 36.85 ms | 23.67 ms | 148.96 ms | 319.53 ms |
| Go (Gin) | POST .../execute (4 REActions) | 4 556.6 req/s | 6.98 ms | 5.43 ms | 15.96 ms | 24.37 ms |
| NestJS (Express) | POST .../execute (4 REActions) | 2 701.3 req/s | 11.74 ms | 10.64 ms | 23.22 ms | 38.73 ms |
| FastAPI (Uvicorn) | POST .../execute (4 REActions) | 1 873.1 req/s | 17.02 ms | 16.46 ms | 22.63 ms | 26.15 ms |

- **Concurrent workflow execution (`POST .../execute`)**: **Go (Gin)** leads at **4 556.6 req/s** (**\~1.7×** NestJS and **\~2.4×** FastAPI) with the lowest p50/p95/p99 latencies — confirming trade-off #3 in section 4, while keeping FastAPI more than sufficient (`1 873.1 req/s`, p99 `26.15 ms`) thanks to async I/O and Redis workers.
- **Note on `GET /about.json`**: Go used `gin.Default()` (with the synchronous `gin.Logger()` middleware active on stdout for every request), whereas NestJS and FastAPI ran without per-request stdout logging.
- **Test suites**: Go (`11/11`), NestJS (`12/12`), FastAPI (`15/15`).
