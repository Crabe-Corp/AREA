# Security Evidence Dossier (`SEC-*`)

> **Defense Principle**: *Security work must be demonstrated, not just described.* Every claim below is backed by reproducible commands and automated tests without exposing real credentials, tokens, or personal data.

---

## Feature: `SEC-GDPR` — Personal Data Compliance (Inventory, Export & Erasure)

- **Security claim**: An authenticated user can inspect what personal data is stored, export a machine-readable JSON archive (excluding all password hashes, refresh token hashes, and encrypted OAuth2 secrets), and permanently delete their account and all owned data (`ON DELETE CASCADE`) without developer intervention.
- **Owner**: `Gregwareeee`

### 1. Personal Data Inventory

| Category | Table | Purpose | Legal Basis | Retention | Excluded Secrets |
|---|---|---|---|---|---|
| Identity & Account Profile | `users` | Auth, localization, workflow ownership | Contract (Art. 6.1.b) | Until `DELETE /api/v1/auth/me` | `password_hash` |
| Linked OIDC Identities | `oidc_accounts` | Google / GitHub SSO binding | Contract (Art. 6.1.b) | Until account deletion (cascade) | None |
| Authentication Sessions | `user_sessions` | Refresh-token rotation & audit | Legitimate interest (Art. 6.1.f) | 7 days / logout / account deletion | `refresh_token_hash` |
| Connected Services | `oauth_tokens` | Execute user Actions & REActions | User consent (Art. 6.1.a) | Until disconnect / account deletion | `encrypted_access_token`, `encrypted_refresh_token`, `nonce_iv` |
| Workflows & Hooks | `areas`, `hooks` | Store & trigger automation pipelines | Contract (Art. 6.1.b) | Until workflow / account deletion | `webhook_secret_hash` |
| Execution Logs | `execution_logs` | Step-by-step run diagnostics | Contract (Art. 6.1.b) | Until workflow / account deletion | None |

### 2. Attack / Non-Compliance Scenario
- **Risk**: Without `GET /api/v1/auth/me/export` and `DELETE /api/v1/auth/me`, a user cannot autonomously exercise GDPR Articles 15, 17, and 20, or an export could accidentally leak `password_hash` / encrypted OAuth tokens, or deleted accounts could leave valid refresh tokens active.

### 3. Reproduction & Verification
```bash
# 1. Export full personal data & inventory (JSON, zero secrets)
curl -s -H "Authorization: Bearer $ACCESS_TOKEN" http://localhost:8080/api/v1/auth/me/export | jq .

# 2. Permanently delete account and cascade-remove all owned records
curl -s -X DELETE -H "Authorization: Bearer $ACCESS_TOKEN" http://localhost:8080/api/v1/auth/me

# 3. Verify old access & refresh tokens are immediately rejected (HTTP 401)
curl -i -H "Authorization: Bearer $ACCESS_TOKEN" http://localhost:8080/api/v1/auth/me
```
- **Automated tests**: `backend/tests/test_auth.py` (`test_sec_gdpr_export_me_inventory_and_no_secrets`, `test_sec_gdpr_delete_me_cascades_and_invalidates_tokens`).
- **UI integration**:
  - **Web**: `frontend/src/web/src/features/settings/SettingsView.tsx` (`Export my GDPR data (JSON)` calling `/api/v1/auth/me/export` and `Delete my account (DELETE /me)` calling `DELETE /api/v1/auth/me`).
  - **Mobile**: `mobile/lib/screens/settings_screen.dart` (`Export my data (JSON)` and `Delete my account (DELETE /me)`).

### 4. Limits & Residual Risks
- Database backups created prior to deletion (`SYS-BACKUP`) retain a point-in-time snapshot until their scheduled rotation expires.

---

## Feature: `SEC-AUTH` — OIDC Hardening & Brute-Force Protection

- **Security claim**: OAuth2/OIDC flows enforce a strict `redirect_uri` allow-list, single-use anti-replay `state` tokens (Redis `SET ... NX EX`), PKCE `S256` on Web and Mobile, system browser isolation (RFC 8252, zero WebView on mobile), and atomic `HTTP 429` (`Retry-After`) rate limiting on auth endpoints.
- **Owner**: `Gregwareeee`

### 1. Attack Scenario
- Open-redirect / token theft via arbitrary `redirect_uri`, OIDC `state` replay within its 10-minute window, authorization-code interception without PKCE, and credential stuffing / brute-force on `/api/v1/auth/login`.

### 2. Reproduction & Verification
```bash
# 1. Off-allowlist redirect_uri rejected (HTTP 400)
curl -i "http://localhost:8080/api/v1/auth/oidc/google/authorize?redirect_uri=https://evil.example/steal"

# 2. Brute-force rate-limit triggered after 3 failed logins in 60s (HTTP 429 + Retry-After)
for i in 1 2 3 4; do
  curl -s -o /dev/null -w "Attempt $i: HTTP %{http_code}\n" \
    -X POST http://localhost:8080/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"nobody@example.com","password":"wrong"}'
done
```
- **Automated tests**: `backend/tests/test_auth.py` (`test_sec_auth_pkce_and_state_anti_replay`, `test_sec_auth_login_rate_limit_429`, `test_oidc_authorize_rejects_unlisted_redirect_uri`), `mobile/test/area_mobile_test.dart` (`SEC-AUTH LoginScreen displays HTTP 429 Retry-After countdown`).
- **Protection locations**: `backend/src/auth/sec_auth.py`, `backend/src/auth/config.py`, `mobile/lib/services/area_api_client.dart` (`PkcePair`, `package:crypto`), `mobile/lib/screens/login_screen.dart`.

### 3. Limits & Residual Risks
- Rate limiting keys on client IP/scope; distributed attacks across many IPs require upstream WAF/reverse-proxy throttling.
