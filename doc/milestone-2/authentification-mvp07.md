# Technical Documentation — Local Authentication (`MVP-07`)

This document describes the architecture, security model, endpoints, and client integration of the **AREA** back-end (`mercury-api`) local authentication system.

---

## 1. Overview & Technical Choices

Authentication combines **short-lived stateless JWTs** for Web/Mobile API calls with **database-backed revocable Refresh Tokens** for session control:

| Component | Technical Choice | Duration / Parameters | Rationale |
|---|---|---|---|
| **Password hashing** | **Argon2id** (`argon2-cffi`) | OWASP default parameters + `check_needs_rehash()` | GPU/ASIC resistant; no plaintext password ever stored |
| **Access Token** | **HS256-signed JWT** (`PyJWT`) | **15 minutes** (`900 s`) | Compatible with Web (React) + Mobile (Flutter); fast stateless verification via `JWT_SECRET` |
| **Refresh Token** | Opaque token (`secrets.token_urlsafe(32)`) | **7 days**, **rotated** on every `/refresh` | Stored as **SHA-256 hash** in `user_sessions`; revocable per device (`/logout`) |
| **Email confirmation** | **Single-use** opaque token | **24 hours**, invalidated on `/resend-verification` | Stored as **SHA-256 hash** in `email_verification_tokens` |
| **Email delivery** | `smtplib` (Python stdlib) | **Mailpit** (`mailpit:1025`) locally / SMTP TLS in prod | Zero extra external dependency; local captures at `http://localhost:8025` |

---

## 2. Full Lifecycle (Sequence Diagram)

```mermaid
sequenceDiagram
    actor User as User (Web / Mobile)
    participant API as mercury-api (FastAPI)
    participant DB as mercury-postgres
    participant Mail as mercury-mailpit / SMTP

    User->>API: POST /api/v1/auth/register (name, email, password)
    API->>DB: INSERT users (is_verified=false, password_hash=Argon2id)
    API->>DB: INSERT email_verification_tokens (token_hash=SHA-256, exp=24h)
    API->>Mail: Send email with link /verify-email?token=RAW_TOKEN
    API-->>User: 201 Created

    User->>API: POST /api/v1/auth/verify (token=RAW_TOKEN)
    API->>DB: Verify token_hash, used_at IS NULL, expires_at > now
    API->>DB: UPDATE users SET is_verified=true & used_at=now
    API-->>User: 200 OK

    User->>API: POST /api/v1/auth/login (email, password)
    API->>DB: Verify Argon2id + is_active + is_verified
    API->>DB: INSERT user_sessions (refresh_token_hash=SHA-256, exp=7d)
    API-->>User: 200 OK (access_token JWT + refresh_token)

    User->>API: GET /api/v1/auth/me (Authorization: Bearer JWT)
    API->>DB: Load active User by user_id (sub claim)
    API-->>User: 200 OK (UserProfileResponse)

    User->>API: POST /api/v1/auth/refresh (refresh_token)
    API->>DB: Revoke old session + create new session (rotation)
    API-->>User: 200 OK (new JWT + new refresh_token)

    User->>API: POST /api/v1/auth/logout (refresh_token)
    API->>DB: UPDATE user_sessions SET revoked_at=now
    API-->>User: 200 OK
```

---

## 3. Code Architecture (`backend/src/auth/`)

| File | Responsibility |
|---|---|
| `backend/src/auth/config.py` | `AuthSettings` (`pydantic-settings`): loads `JWT_SECRET` (**fail-fast**, rejects `[PUT_JWT_SECRET_HERE]`), expiration durations, and optional SMTP settings |
| `backend/src/auth/security.py` | Cryptographic primitives: `hash_password`, `verify_password`, `generate_opaque_token`, `hash_token` (SHA-256), `create_access_token`, `decode_access_token` |
| `backend/src/auth/repository.py` | `AuthRepository`: async SQLAlchemy PostgreSQL queries on `users`, `email_verification_tokens`, and `user_sessions` |
| `backend/src/auth/dependencies.py` | Reusable FastAPI dependency `get_current_user` (`HTTPBearer` → JWT validation → active `User` lookup) |
| `backend/src/auth/email.py` | `EmailSender`: SMTP delivery (FR/EN) with confirmation link; clean fallback with zero secret leaks if `SMTP_HOST` is unset |
| `backend/src/schemas/auth.py` | Pydantic contracts: `RegisterRequest`, `VerifyEmailRequest`, `ResendVerificationRequest`, `LoginRequest`, `RefreshRequest`, `LogoutRequest`, `TokenResponse`, `UserProfileResponse` |
| `backend/src/routes/auth.py` | Implementation of the 6 local `/api/v1/auth/*` routes (plus the `/oidc/{provider}` stub reserved for `MVP-08`) |

---

## 4. Endpoint Contract (`/api/v1/auth`)

| Method & Route | Auth Required | JSON Body | HTTP Status Codes |
|---|---|---|---|
| `POST /api/v1/auth/register` | No | `{name, email, password, locale}` | `201` created, `409` email already taken, `422` validation error |
| `POST /api/v1/auth/verify` | No | `{token}` | `200` verified, `400` invalid/expired/already-used token |
| `POST /api/v1/auth/resend-verification` | No | `{email}` | `200` always generic (anti-enumeration); invalidates previous tokens and resends a link if unverified |
| `POST /api/v1/auth/login` | No | `{email, password}` | `200` (`TokenResponse`), `401` invalid credentials, `403` unverified or disabled account |
| `POST /api/v1/auth/refresh` | No | `{refresh_token}` | `200` (new pair + rotation), `401` invalid/revoked/expired token |
| `GET /api/v1/auth/me` | **Bearer JWT** | — | `200` (`UserProfileResponse`), `401` missing/invalid/expired token or inactive account |
| `POST /api/v1/auth/logout` | No | `{refresh_token}` | `200` (idempotent, revokes session in DB) |

---

## 5. Front-end Integration Guide (Web React & Mobile Flutter)

1. **Email confirmation page (Web)**:
   - Expose a front-end route **`/verify-email`**.
   - Read the `?token=...` query parameter and automatically send `POST /api/v1/auth/verify` with `{"token": "..."}`.
   - On `400` (expired link), offer a button calling `POST /api/v1/auth/resend-verification` with `{"email": "..."}`.
2. **Authenticated requests**:
   - Send `Authorization: Bearer <access_token>` on all protected routes (`/me`, `/workflows`, `/services`, etc.).
3. **Automatic renewal**:
   - On `401` (JWT expired after 15 min), call `POST /api/v1/auth/refresh` with the stored `refresh_token`, then **replace both tokens** (mandatory rotation: the previous `refresh_token` is immediately revoked).
4. **Logout**:
   - Call `POST /api/v1/auth/logout` with `{"refresh_token": "..."}` and clear tokens from local storage.

---

## 6. Security & Compliance (`SYS-SECRETS`)

- **Zero plaintext secrets in the database**:
  - `users.password_hash` stores an Argon2id hash (`$argon2id$...`).
  - `email_verification_tokens.token_hash` and `user_sessions.refresh_token_hash` store only SHA-256 digests.
- **Zero secrets in logs**: no password, JWT, refresh token, or verification token is ever written to logs.
- **Fail-Fast policy**: `AuthSettings` refuses to start if `JWT_SECRET` is empty or still set to `[PUT_JWT_SECRET_HERE]`.
- **Anti-enumeration**:
  - `/login` returns the exact same generic message (`"Invalid email or password."`) whether the email exists or not.
  - `/resend-verification` always returns `200 OK` regardless of account status.
- **Refresh Token rotation**: every `/refresh` call sets `revoked_at = now()` on the old session; any replay attempt fails with `401`.

---

## 7. Environment Variables

| Variable | Required | Default (Docker dev) | Description |
|---|---|---|---|
| `JWT_SECRET` | **Yes** | *(none — fail-fast)* | Secret key for HS256 JWT signing |
| `SMTP_HOST` | No | `mailpit` | SMTP host (`mailpit` locally, external SMTP server in prod) |
| `SMTP_PORT` | No | `1025` | SMTP port (`1025` Mailpit, `587` STARTTLS in prod) |
| `SMTP_USE_TLS` | No | `false` | Enable STARTTLS (`true` in prod) |
| `SMTP_FROM` | No | `no-reply@area.local` | Sender address |
| `SMTP_USER` / `SMTP_PASSWORD` | No | *(empty)* | SMTP credentials (not needed with Mailpit) |
| `APP_BASE_URL` | No | `http://localhost:8081` | Base URL used to build the `/verify-email?token=...` link |

---

## 8. Tests

### Automated tests (`pytest` / **JamesWebb** CI)
```bash
cd backend && pytest -v tests/test_auth.py
```
Covers `AuthSettings` validation, Argon2id, SHA-256, JWT (valid, bad signature, expired), the full `register → verify → login → me → refresh → logout` lifecycle, and `resend-verification` without requiring an external PostgreSQL server.

### Quick manual test with Mailpit
1. Start the back-end stack: `docker compose up -d --build postgres redis mailpit svc_discord svc_github api worker`
2. Call `POST http://localhost:8080/api/v1/auth/register`
3. Open **`http://localhost:8025`** (Mailpit) to retrieve the token from the confirmation email
4. Chain `/verify` → `/login` → `/me` → `/refresh` → `/logout`
