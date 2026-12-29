# Security Evidence Dossier (`SEC-*`)

> **Defense Principle**: *Security work must be demonstrated, not just described.* Every claim below is backed by reproducible commands and automated tests without exposing real credentials, tokens, or personal data.

---

## Feature: `SEC-SSRF` — Outbound SSRF & DNS Rebinding Protection

- **Security claim**: All user-controlled outbound URLs (OAuth2 `authorize_url`/`token_url`, AI custom `base_url`, Jenkins `base_url`, Discord webhooks) block loopback, private RFC1918, link-local, cloud metadata (`169.254.169.254`, `metadata.google.internal`), IPv4-mapped IPv6 (`::ffff:127.0.0.1`), single-label internal Docker/Kubernetes hostnames (`postgres`, `redis`, `svc_github`), unsafe HTTP redirects (`follow_redirects=False`), and DNS rebinding, while emitting structured `[SEC-SSRF]` warning logs without leaking secrets.
- **Owner**: `Gregwareeee`

### 1. Attack Scenario
- **Attacker & starting point**: Authenticated user configuring a custom OAuth2 service (`PUT /api/v1/services/{service}/oauth-config`), an AI node custom `base_url`, or a Jenkins connector `base_url`.
- **Target / asset at risk**: Internal Docker/K8s services (`postgres:5432`, `redis:6379`, `svc_github:8000`, `api:8080`), host loopback (`127.0.0.1`, `[::1]`), and cloud instance metadata (`169.254.169.254`).
- **Action performed**: Submitting internal IPs, decimal/mapped IPs (`http://2130706433`, `http://[::ffff:127.0.0.1]`), single-label container names, or a domain resolving first to a public IP and then rebinding to `169.254.169.254` / `127.0.0.1`.
- **Expected impact without protection**: Server probes internal infrastructure, leaks cloud metadata or internal service responses, or hits unauthenticated internal endpoints.

### 2. Reproduction & Verification
```bash
# 1. Attempt to register an OAuth2 service targeting cloud metadata or internal Docker service (HTTP 422)
curl -i -X PUT "http://localhost:8080/api/v1/services/evil/oauth-config" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"authorize_url":"https://example.com/auth","token_url":"http://169.254.169.254/latest/meta-data"}'

curl -i -X PUT "http://localhost:8080/api/v1/services/evil2/oauth-config" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"authorize_url":"https://example.com/auth","token_url":"http://postgres:5432"}'

# 2. Run automated SSRF + DNS rebinding + log verification tests
pytest backend/tests/test_ssrf.py services/jenkins/tests/test_ssrf.py -v
```

### 3. Protection Locations
- **Core guard**: `backend/src/security/ssrf.py` (`validate_outbound_url`, `validate_outbound_url_with_dns`, `SSRFProtectedTransport`).
- **OAuth2 custom providers**: `backend/src/routes/services.py` (`PUT /{service}/oauth-config`) + `backend/src/services/oauth_providers.py` (`SSRFProtectedTransport` + `follow_redirects=False`).
- **AI connector**: `backend/src/ai/provider.py` (`validate_provider_base_url`) + `backend/src/connectors/ai.py` (`SSRFProtectedTransport` + `follow_redirects=False`).
- **Jenkins & Discord connectors**: `services/jenkins/src/security.py`, `services/jenkins/src/main.py`, `services/discord/src/security.py`, `services/discord/src/main.py`.

### 4. Limits & Residual Risks
- Application-level DNS validation narrows the TOCTOU window by re-resolving on every outbound request and disabling automatic redirects (`follow_redirects=False`), but defense-in-depth egress firewall / Kubernetes `NetworkPolicy` remains recommended in production clusters to prevent sub-millisecond kernel-level DNS races.
