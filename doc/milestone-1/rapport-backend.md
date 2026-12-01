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
<table header-row="true" header-column="true">
<tr>
<td>Evaluation Criteria</td>
<td>Option 1: NestJS (TypeScript)</td>
<td>**Option 2: FastAPI (Python) — Selected ✅**</td>
<td>Option 3: Gin (Go)</td>
</tr>
<tr>
<td>Performance & Scalability</td>
<td>✅ Very good (async Node, easy BullMQ + Redis workers)</td>
<td>✅ Good (async Python `uvicorn`/`uvloop`, Celery/ARQ + Redis workers)</td>
<td>✅ Excellent (native goroutines, very low HTTP/engine benchmarks)</td>
</tr>
<tr>
<td>Security & OAuth2 / OIDC Auth</td>
<td>✅ Mature libs (Passport, Arctic), built-in Guards & Rate-limit</td>
<td>✅ Solid (Authlib / httpx-oauth, FastAPI dependencies, Pydantic v2)</td>
<td>⚠️ Lower-level (`x/oauth2`, more boilerplate code to write)</td>
</tr>
<tr>
<td>OpenAPI Contract / Typing</td>
<td>✅ Auto Swagger generation via DTO (`@nestjs/swagger`), but decorator boilerplate</td>
<td>✅ **Native via Pydantic v2** (OpenAPI v3 + Swagger/Redoc included with zero drift)</td>
<td>❌ Comments + manual generation (`swag init`), risk of spec ↔ code drift</td>
</tr>
<tr>
<td>Velocity & Learning Curve</td>
<td>⚠️ Heavy initial architecture (Modules, DI, TS 7 / `ts-jest` friction)</td>
<td>✅ **Very fast to start**, lightweight syntax, 15 tests in **0.55 s**</td>
<td>⚠️ More verbose for error handling and JSON typing</td>
</tr>
<tr>
<td>Ecosystem & Maintenance</td>
<td>✅ Huge NPM ecosystem, easy ESLint/Jest/npm audit in CI</td>
<td>✅ Very good SDK/AI ecosystem (`httpx`), Ruff/Pytest/pip-audit in CI</td>
<td>✅ Single binary, golangci-lint, but fewer official third-party SDKs</td>
</tr>
</table>
---
## 3. POC Protocol & Results (Exploratory Code)
- **Hypothesis / Critical Points Tested**:
	1. Automatic generation of the **OpenAPI v3** contract (Swagger UI + raw JSON).
	2. **Dynamic discovery** (`/about.json`) powered by a modular registry (`ServiceRegistry`) exposing 5 services (Google, GitHub, Discord, Microsoft, Notion).
	3. **Structural validation on save** (`POST /api/workflows`): mandatory trigger, known services/actions/reactions, unique IDs, max 1 non-nested condition, static verification of `{{ scope.key }}` variables.
	4. **Strict & secure interpolation**: recursive substitution without `eval()`/`exec()`, blocking code injection and special attributes (`__class__`, `__proto__`, `constructor`), deterministic error on missing key.
	5. **Linear & conditional execution engine**: IF/ELSE branching (2 terminal branches without merging) and demo scenario chaining **4 REActions** (Discord + Teams + Google Calendar + Notion).
- **POC Git Branch / Folders**: `poc/backend` branch — 3 POCs built at **functional parity**:
	- `poc/backend/FastAPI` *(Python / FastAPI + Pydantic v2 + Pytest)*
	- `poc/backend/NestJS` *(TypeScript / NestJS 11 + Swagger + Jest)*
	- `poc/backend/GO` *(Go / Gin + Swaggo + benchmarks)*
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
Source: `poc/benchmark.md` — Measurements run on **AMD Ryzen 7 7800X3D 8-Core** (`windows/amd64`, Go `go1.27.4`, Node.js `v24.11.0`, Python/Uvicorn).
### A. Go Back-end Micro-benchmarks (Gin) — In-Memory
Command: `go test -v "-bench=." -benchmem "-run=NONE" . ./internal/engine` (`poc/backend/GO/`).
<table header-row="true">
<tr>
<td>Benchmark</td>
<td>Iterations</td>
<td>Latency (ns/op)</td>
<td>Memory (B/op)</td>
<td>Allocations (allocs/op)</td>
</tr>
<tr>
<td>BenchmarkInterpolator_InterpolateMap</td>
<td>436 442</td>
<td>2 656 ns/op (\~2.66 µs)</td>
<td>1 120 B/op</td>
<td>31 allocs/op</td>
</tr>
<tr>
<td>BenchmarkValidator_Validate</td>
<td>222 691</td>
<td>5 553 ns/op (\~5.55 µs)</td>
<td>2 397 B/op</td>
<td>62 allocs/op</td>
</tr>
<tr>
<td>BenchmarkEngine_Execute4Reactions</td>
<td>59 800</td>
<td>21 073 ns/op (\~21.1 µs)</td>
<td>11 866 B/op</td>
<td>243 allocs/op</td>
</tr>
<tr>
<td>BenchmarkHTTP_About (GET /about.json)</td>
<td>127 672</td>
<td>21 382 ns/op (\~21.4 µs)</td>
<td>9 786 B/op</td>
<td>44 allocs/op</td>
</tr>
<tr>
<td>BenchmarkHTTP_ExecuteDemoWorkflow (POST /execute, 4 REActions)</td>
<td>14 487</td>
<td>84 849 ns/op (\~84.8 µs)</td>
<td>28 993 B/op</td>
<td>370 allocs/op</td>
</tr>
</table>
- Full in-memory HTTP execution of a conditional 4-REAction workflow (JSON binding + structural validation + `{{ scope.key }}` interpolation + condition evaluation) takes **\~85 µs** (`11/11` tests passed).
### B. Cross-Language HTTP Benchmark (Go vs NestJS vs FastAPI)
Live loopback HTTP benchmark (`127.0.0.1`, 30 warmup requests, `0` errors across all runs): **Go (Gin)** compiled binary (`area-poc-go.exe`), **NestJS (Express)** compiled (`node dist/main.js`), **FastAPI (Uvicorn)** (`uvicorn src.main:app --log-level warning`).
**Sequential (`concurrency = 1`, `1 000` requests):**
<table header-row="true">
<tr>
<td>Backend</td>
<td>Endpoint</td>
<td>Throughput</td>
<td>Mean</td>
<td>p50</td>
<td>p95</td>
<td>p99</td>
</tr>
<tr>
<td>Go (Gin)</td>
<td>GET /about.json</td>
<td>909.8 req/s</td>
<td>1.10 ms</td>
<td>0.53 ms</td>
<td>3.61 ms</td>
<td>10.91 ms</td>
</tr>
<tr>
<td>NestJS (Express)</td>
<td>GET /about.json</td>
<td>3 166.4 req/s</td>
<td>0.32 ms</td>
<td>0.00 ms</td>
<td>1.00 ms</td>
<td>2.30 ms</td>
</tr>
<tr>
<td>FastAPI (Uvicorn)</td>
<td>GET /about.json</td>
<td>919.1 req/s</td>
<td>1.09 ms</td>
<td>0.74 ms</td>
<td>2.21 ms</td>
<td>5.08 ms</td>
</tr>
<tr>
<td>Go (Gin)</td>
<td>POST .../execute (4 REActions)</td>
<td>1 105.0 req/s</td>
<td>0.90 ms</td>
<td>0.53 ms</td>
<td>2.98 ms</td>
<td>6.82 ms</td>
</tr>
<tr>
<td>NestJS (Express)</td>
<td>POST .../execute (4 REActions)</td>
<td>1 339.9 req/s</td>
<td>0.75 ms</td>
<td>0.51 ms</td>
<td>2.52 ms</td>
<td>5.54 ms</td>
</tr>
<tr>
<td>FastAPI (Uvicorn)</td>
<td>POST .../execute (4 REActions)</td>
<td>727.6 req/s</td>
<td>1.37 ms</td>
<td>0.89 ms</td>
<td>4.52 ms</td>
<td>9.03 ms</td>
</tr>
</table>
**Concurrent (`concurrency = 32`, `2 000` requests):**
<table header-row="true">
<tr>
<td>Backend</td>
<td>Endpoint</td>
<td>Throughput</td>
<td>Mean</td>
<td>p50</td>
<td>p95</td>
<td>p99</td>
</tr>
<tr>
<td>Go (Gin)</td>
<td>GET /about.json</td>
<td>1 780.0 req/s</td>
<td>17.79 ms</td>
<td>16.12 ms</td>
<td>36.20 ms</td>
<td>58.61 ms</td>
</tr>
<tr>
<td>NestJS (Express)</td>
<td>GET /about.json</td>
<td>5 030.4 req/s</td>
<td>6.26 ms</td>
<td>5.10 ms</td>
<td>12.44 ms</td>
<td>28.47 ms</td>
</tr>
<tr>
<td>FastAPI (Uvicorn)</td>
<td>GET /about.json</td>
<td>865.2 req/s</td>
<td>36.85 ms</td>
<td>23.67 ms</td>
<td>148.96 ms</td>
<td>319.53 ms</td>
</tr>
<tr>
<td>Go (Gin)</td>
<td>POST .../execute (4 REActions)</td>
<td>4 556.6 req/s</td>
<td>6.98 ms</td>
<td>5.43 ms</td>
<td>15.96 ms</td>
<td>24.37 ms</td>
</tr>
<tr>
<td>NestJS (Express)</td>
<td>POST .../execute (4 REActions)</td>
<td>2 701.3 req/s</td>
<td>11.74 ms</td>
<td>10.64 ms</td>
<td>23.22 ms</td>
<td>38.73 ms</td>
</tr>
<tr>
<td>FastAPI (Uvicorn)</td>
<td>POST .../execute (4 REActions)</td>
<td>1 873.1 req/s</td>
<td>17.02 ms</td>
<td>16.46 ms</td>
<td>22.63 ms</td>
<td>26.15 ms</td>
</tr>
</table>
- **Concurrent workflow execution (`POST .../execute`)**: **Go (Gin)** leads at **4 556.6 req/s** (**\~1.7×** NestJS and **\~2.4×** FastAPI) with the lowest p50/p95/p99 latencies — confirming trade-off #3 in section 4, while keeping FastAPI more than sufficient (`1 873.1 req/s`, p99 `26.15 ms`) thanks to async I/O and Redis workers.
- **Note on `GET /about.json`**: Go used `gin.Default()` (with the synchronous `gin.Logger()` middleware active on stdout for every request), whereas NestJS and FastAPI ran without per-request stdout logging.
- **Test suites**: Go (`11/11`), NestJS (`12/12`), FastAPI (`15/15`).
