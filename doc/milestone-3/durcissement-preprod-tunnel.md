# Démarche de Durcissement & Déploiement Pré-Production (Cloudflare Tunnel)

Ce document décrit l'audit de sécurité réalisé avant la première exposition publique d'**AREA** via un **Cloudflare Tunnel**, les correctifs appliqués dans le code et l'infrastructure, ainsi que la checklist complète de mise en pré-production.

---

## 1. Architecture d'exposition

```mermaid
flowchart LR
    User["Utilisateur / Jury\n(HTTPS)"] --> CF["Cloudflare Edge\n(TLS + Bot Fight Mode + WAF)"]
    CF -->|"Tunnel chiffré"| Proxy["mercury-proxy (Nginx :8081)\nHeaders sécu + Rate-limit + X-Real-IP"]
    Proxy --> Web["mercury-web (127.0.0.1:3000)"]
    Proxy --> API["mercury-api (127.0.0.1:8080)\nAuth IP réelle + Admin OAuth + Anti-SSRF"]
    API --> PG[("PostgreSQL")]
    API --> Redis[("Redis")]
    Redis --> Worker["mercury-worker (healthy via ping Redis)"]
```

Seul **`mercury-proxy`** reçoit le trafic externe via le tunnel. Tous les services internes et interfaces d'administration/dev sont isolés sur les réseaux Docker ou liés strictement à `127.0.0.1`.

---

## 2. Points corrigés avant exposition

| Sévérité | Problème identifié | Correction appliquée | Fichiers |
|---|---|---|---|
| **CRITIQUE** | `GET`/`PUT /api/v1/services/{service}/oauth-config` accessible à tout utilisateur connecté (risque de détournement OAuth global + SSRF via `token_url`). | Restriction stricte au rôle `admin` (`403 Forbidden` sinon) + validation anti-SSRF sur `authorize_url` et `token_url` (`https://` uniquement, blocage `localhost`, `.local`/`.internal`, noms Docker sans domaine, IPs privées/loopback/link-local). | [routes/services.py](../../backend/src/routes/services.py), [schemas/services.py](../../backend/src/schemas/services.py) |
| **ÉLEVÉ** | Rate-limiting auth (`3/min`) basé sur `request.client.host`, qui vaut toujours l'IP du conteneur Nginx derrière un reverse proxy (1 bot pouvait bloquer tous les utilisateurs légitimes). | Extraction de la vraie IP client (`CF-Connecting-IP` → `X-Real-IP` → `X-Forwarded-For`) uniquement si le pair TCP est un proxy privé/loopback de confiance + `limit_req_zone` Nginx par `$client_real_ip` sur `/api/v1/auth/` (`10r/m`, `burst=10`, HTTP `429`). | [routes/auth.py](../../backend/src/routes/auth.py), [nginx.conf](../../reverse-proxy/nginx.conf) |
| **MOYEN** | Nginx sans headers de sécurité, `server_tokens` actif, pas de limite de taille de requête et `X-Forwarded-Proto` écrasé en `http`. | Ajout de `server_tokens off`, `client_max_body_size 2m`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, et préservation de `X-Forwarded-Proto` via `map`. | [nginx.conf](../../reverse-proxy/nginx.conf) |
| **MOYEN** | Ports de dev/admin (`Mailpit :8025` sans auth, `API :8080`, `Web :3000`, `Grafana :3001`, `Prometheus :9090`) exposés sur `0.0.0.0`. | Binding strict sur `127.0.0.1:` dans Docker Compose afin qu'aucun port de dev ne soit joignable sur le LAN / Tailscale. | [docker-compose.yml](../../docker-compose.yml) |
| **MINEUR** | `mercury-worker` affiché `unhealthy` car il héritait du `HEALTHCHECK` HTTP `:8080` de l'image API. | Surcharge du `healthcheck` du worker par un ping Redis léger (`redis.from_url(REDIS_URL).ping()`). | [docker-compose.yml](../../docker-compose.yml) |

### Décision sur `/docs`, `/openapi.json`, `/about.json` et `/health`
Ces endpoints restent volontairement accessibles via le reverse proxy : ils font partie du contrat fonctionnel évalué (OpenAPI v3, Service Discovery AREA, `SYS-HEALTH`) et n'exposent ni secrets ni stacktraces. L'ensemble des opérations d'écriture ou d'administration reste protégé par JWT, RBAC (`admin`), validation anti-SSRF et rate-limiting.

---

## 3. Checklist de déploiement Pré-Production

### 1. Variables `.env` à adapter au domaine public
```env
APP_BASE_URL=https://<ton-domaine>
HOOKS_PUBLIC_BASE_URL=https://<ton-domaine>
CORS_ALLOW_ORIGINS=https://<ton-domaine>,http://localhost:8081
```
Vérifier également que `JWT_SECRET`, `TOKEN_ENCRYPTION_KEY`, `INTERNAL_SERVICE_SECRET` et `POSTGRES_PASSWORD` sont des secrets forts uniques (aucun placeholder `[PUT_...]`).

### 2. Mettre à jour les Redirect URIs OAuth2 chez les providers
- **Google Cloud Console** : ajouter `https://<ton-domaine>/login` (OIDC) et `https://<ton-domaine>/services?service=google` (services).
- **GitHub OAuth App** : `https://<ton-domaine>/services?service=github`.
- **Notion Integration** : `https://<ton-domaine>/services?service=notion`.

### 3. Reconstruire et vérifier les conteneurs
```bash
docker compose up -d --build
docker compose ps
```
Vérifier que :
- `mercury-api`, `mercury-worker`, `mercury-postgres`, `mercury-redis`, `mercury-svc-github`, `mercury-svc-discord` sont **`healthy`** ;
- `ss -tulpn` confirme que les ports dev (`8025`, `8080`, `3000`, `3001`, `9090`) n'écoutent que sur `127.0.0.1`.

### 4. Promouvoir un compte administrateur (pour configurer OAuth2 via l'UI)
```bash
docker compose exec postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
  -c "UPDATE users SET role = 'admin' WHERE email = 'ton-email@example.com';"
```

### 5. Réglages recommandés côté Cloudflare Dashboard
- **SSL/TLS → Edge Certificates** : activer **Always Use HTTPS**.
- **Security → Bots** : activer **Bot Fight Mode**.
- **Security → WAF (Custom Rules)** *(optionnel)* : bloquer les requêtes contenant `.php`, `wp-login`, `wp-admin`, `.git` pour couper le bruit des scanners automatisés en amont du serveur.

---

## 4. Vérification automatisée

```bash
cd backend
.venv/bin/pytest -v tests/test_services_oauth.py
```
Le test `test_oauth_config_requires_admin_and_blocks_ssrf_urls` valide automatiquement :
- le rejet `403` d'un utilisateur standard (`role="user"`) sur `GET`/`PUT /oauth-config` ;
- le rejet `422` des URLs non-HTTPS ou internes/privées (`http://`, `127.0.0.1`, `169.254.169.254`, `svc_github`, `localhost`).
