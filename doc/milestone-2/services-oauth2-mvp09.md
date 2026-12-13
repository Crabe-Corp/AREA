# Connexion aux Services Externes — OAuth2, Clés API & Chiffrement (`MVP-09` / `SEC-CRYPTO`)

Cette documentation décrit le fonctionnement complet de la connexion aux services externes dans **AREA**, la configuration modulaire (zéro code Python à modifier pour ajouter un provider OAuth2), le chiffrement des tokens en base (**AES-256-GCM**) et l'utilisation côté Frontend.

---

## 1. Vue d'ensemble de l'architecture

```mermaid
flowchart LR
    UI["Frontend Web\nServicesView • OAuthConfigForm • ApiKeyConfigForm"]
    API["FastAPI\n/api/v1/services/*"]
    Resolver["Résolveur Config\nDB → .env → oauth_providers.json"]
    Cipher["TokenCipher (SEC-CRYPTO)\nAES-256-GCM + HKDF-SHA256"]
    PG[("PostgreSQL\nservices • oauth_tokens")]
    Provider["Provider externe\nGitHub • Google • Notion • Custom"]
    Creds["PostgresCredentialProvider\nDéchiffrement + Auto-refresh"]
    Worker["Worker / Preflight / Poller\n→ Microservices (svc_github, svc_discord)"]

    UI --> API
    API --> Resolver
    API --> Cipher
    API --> Provider
    Cipher --> PG
    PG --> Creds
    Creds --> Worker
```

### Fichiers clés
- **Config déclarative** : [backend/config/oauth_providers.json](../../backend/config/oauth_providers.json)
- **Client & résolveur OAuth2** : [backend/src/services/oauth_providers.py](../../backend/src/services/oauth_providers.py)
- **Chiffrement AES-256-GCM** : [backend/src/services/crypto.py](../../backend/src/services/crypto.py)
- **Provider de credentials (DB + auto-refresh)** : [backend/src/services/credentials.py](../../backend/src/services/credentials.py)
- **Routes HTTP** : [backend/src/routes/services.py](../../backend/src/routes/services.py)
- **Schémas Pydantic** : [backend/src/schemas/services.py](../../backend/src/schemas/services.py)
- **Formulaires Web** : [ServicesView.tsx](../../frontend/src/web/src/features/services/ServicesView.tsx), [OAuthConfigForm.tsx](../../frontend/src/web/src/features/services/OAuthConfigForm.tsx), [ApiKeyConfigForm.tsx](../../frontend/src/web/src/features/services/ApiKeyConfigForm.tsx)

---

## 2. Configuration modulaire des services OAuth2 (3 niveaux de priorité)

La résolution d'un provider OAuth2 (`resolve_oauth_provider()`) fusionne **3 sources** de la moins prioritaire à la plus prioritaire :

1. **Fichier déclaratif JSON** (`backend/config/oauth_providers.json`, chemin surchargeable via `OAUTH_PROVIDERS_CONFIG_PATH` ou inline via `OAUTH_PROVIDERS_JSON`) :
   - Contient les URLs, scopes, méthode d'envoi au token endpoint et paramètres supplémentaires par défaut pour `github`, `google`, `notion`.
2. **Variables d'environnement `.env` dynamiques** :
   - Pour **n'importe quel service** `<SERVICE>` (en majuscules, `-` remplacé par `_`, ex. `GITHUB`, `GOOGLE`, `SPOTIFY`), les variables suivantes sont lues automatiquement :

| Variable `.env` | Obligatoire | Rôle / Exemple |
|---|---|---|
| `TOKEN_ENCRYPTION_KEY` | **Oui** | Clé maître AES-256-GCM (`python3 -c "import secrets; print(secrets.token_urlsafe(32))"`) |
| `APP_BASE_URL` | Non | URL publique du client web pour la `redirect_uri` par défaut (`http://localhost:8081`) |
| `OAUTH_STATE_EXPIRE_MINUTES` | Non | Durée de validité du JWT `state` OAuth2 (défaut : `10`) |
| `OAUTH_PROVIDERS_CONFIG_PATH` | Non | Chemin alternatif vers un fichier JSON de providers |
| `OAUTH_PROVIDERS_JSON` | Non | Surcharge JSON inline de providers |
| `<SERVICE>_CLIENT_ID` | **Oui** (si pas en DB) | Identifiant OAuth2 du provider |
| `<SERVICE>_CLIENT_SECRET` | **Oui** (si pas en DB) | Secret OAuth2 du provider |
| `<SERVICE>_REDIRECT_URI` | Non | Surcharge de la callback URL (défaut : `{APP_BASE_URL}/services?service={service}`) |
| `<SERVICE>_AUTHORIZE_URL` | Si hors JSON | URL d'autorisation OAuth2 (ex. `https://accounts.spotify.com/authorize`) |
| `<SERVICE>_TOKEN_URL` | Si hors JSON | URL d'échange de code (ex. `https://accounts.spotify.com/api/token`) |
| `<SERVICE>_SCOPES` | Non | Scopes séparés par espaces ou virgules |
| `<SERVICE>_TOKEN_AUTH_METHOD` | Non | `body` (standard GitHub/Google) ou `basic_json` (HTTP Basic + JSON, ex. Notion) |
| `<SERVICE>_SUPPORTS_REFRESH` | Non | `true` / `false` — active le rafraîchissement automatique du token |
| `<SERVICE>_EXTRA_AUTHORIZE_PARAMS` | Non | Paramètres supplémentaires querystring (ex. `access_type=offline&prompt=consent`) |

3. **Surcharge en base PostgreSQL (Formulaire Web)** :
   - Enregistrée via `PUT /api/v1/services/{service}/oauth-config` dans `services.metadata["oauth_config"]`.
   - Le `client_secret` est **chiffré en AES-256-GCM** avant écriture et n'est **jamais** renvoyé en clair par l'API (`has_client_secret: true` uniquement).
   - Permet de configurer ou modifier un provider à chaud sans redémarrer Docker.

---

## 3. Guide de configuration par service

### Prérequis commun
Dans `.env` :
```env
TOKEN_ENCRYPTION_KEY=<clé_générée_32_octets>
APP_BASE_URL=http://localhost:8081
```

### Services OAuth2 intégrés
| Service | Où créer l'application OAuth2 | Redirect URI à renseigner | Scopes par défaut |
|---|---|---|---|
| **GitHub** | GitHub → *Settings → Developer settings → OAuth Apps* | `http://localhost:8081/services?service=github` | `repo`, `read:user` |
| **Google** | Google Cloud Console → *APIs & Services → Credentials* (activer Gmail + Calendar API) | `http://localhost:8081/services?service=google` | `openid`, `email`, `profile`, `gmail.readonly`, `gmail.send`, `calendar.events` |
| **Notion** | `https://www.notion.so/my-integrations` (type *Public*) | `http://localhost:8081/services?service=notion` | *(géré côté Notion)* |

### Ajouter un nouveau service OAuth2 (zéro code Python)
- **Option Web** : onglet **Services** → **« + Ajouter un service OAuth2 »** → remplir `slug`, `Authorize URL`, `Token URL`, `Scopes`, `Client ID`, `Client Secret` → **Enregistrer**.
- **Option `.env`** : ajouter les variables `<SERVICE>_AUTHORIZE_URL`, `<SERVICE>_TOKEN_URL`, `<SERVICE>_CLIENT_ID`, `<SERVICE>_CLIENT_SECRET`, etc.

### Services par Clés API (`auth_type = "api_key"`)
Certains services n'utilisent pas OAuth2 (ex. **Discord** et **Jenkins**) :
- **Discord** attend `webhook_url` (envoi de messages sur un salon) et/ou `bot_token` (polling de messages et vérification live `/credentials/verify`).
- Côté Frontend : onglet **Services** → bouton **« Connecter »** ou **« Clés API »** → ouvre `ApiKeyConfigForm` et envoie `POST /api/v1/services/{service}/credentials`.
- Les clés sont sérialisées en JSON puis **chiffrées en AES-256-GCM** dans `oauth_tokens`.

---

## 4. Référence des endpoints `/api/v1/services`

Tous les endpoints exigent un utilisateur authentifié (`Authorization: Bearer <access_token>`).

| Méthode & Route | Description |
|---|---|
| `GET /api/v1/services` | Liste tous les services (catalogue + services custom en base) et le statut de connexion de l'utilisateur (`connected`, `scopes`, `expires_at`). |
| `GET /api/v1/services/{service}/oauth-config` | Retourne la configuration OAuth2 effective (`source: "db" \| "env" \| "file" \| "none"`, `has_client_secret`, `configured`). Ne renvoie jamais `client_secret`. |
| `PUT /api/v1/services/{service}/oauth-config` | Crée ou met à jour la config OAuth2 d'un service en base (`client_secret` chiffré AES-256-GCM ; laisser vide conserve le secret existant). |
| `GET /api/v1/services/{service}/authorize` | Génère un `state` JWT signé (10 min, lié à `user_id` + `service` + `nonce`) et renvoie `{ authorization_url, state }`. |
| `GET /api/v1/services/{service}/callback?code=...&state=...` | Vérifie le `state` (rejet `400` si expiré/invalide/mauvais user ou service), échange le `code` contre les tokens, révoque l'ancien token actif et stocke les nouveaux tokens chiffrés. |
| `POST /api/v1/services/{service}/credentials` | Enregistre des clés API chiffrées pour un service `api_key` (ex. Discord `webhook_url` / `bot_token`). |
| `DELETE /api/v1/services/{service}` | Révoque les tokens actifs de l'utilisateur (`revoked_at = now()`). |

---

## 5. Sécurité & chiffrement (`SEC-CRYPTO`)

- **Algorithme** : `AES-256-GCM` authentifié (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`).
- **Dérivation de clé** : `HKDF-SHA256` (32 octets) depuis `TOKEN_ENCRYPTION_KEY` avec sel et info dédiés (`area-mvp09-oauth-token-salt-v1` / `area-oauth-token-aes256gcm`), séparé cryptographiquement des secrets webhooks (`hooks/crypto.py`).
- **Nonce unique** : 96 bits (`os.urandom(12)`) générés à chaque chiffrement. Le `refresh_token` utilise son propre nonce distinct (stocké sous la forme `<nonce_b64>:<ciphertext_b64>`) pour ne jamais réutiliser le `nonce_iv` de l'`access_token`.
- **AAD (Associated Authenticated Data)** :
  - Tokens utilisateur : `f"{user_id}:{service}"` (empêche de déplacer un ciphertext vers un autre utilisateur ou service).
  - Secrets provider en base : `f"service-oauth-secret:{service}"`.
- **Auto-refresh transparent** : `PostgresCredentialProvider.get_credentials(user_id, service)` déchiffre le token à la volée pour le Preflight, le HookScheduler et le Worker. Si `expires_at` est dépassé (ou à moins de 60 s) et qu'un `refresh_token` est présent sur un provider `supports_refresh=True`, il rafraîchit le token, re-chiffre le nouveau bundle avec de nouveaux nonces et met à jour `oauth_tokens`.

---

## 6. Tests automatisés

```bash
cd backend
.venv/bin/pytest -v tests/test_service_oauth_providers.py tests/test_services_oauth.py
```

Couvre :
- Chargement déclaratif JSON + surcharge dynamique `.env` (y compris ajout d'un service custom sans code Python).
- Chiffrement/déchiffrement `TokenCipher`, rejet d'AAD falsifié, rejet de clé placeholder.
- Protection du `state` JWT (service mismatch, user mismatch).
- Cycle complet `PUT/GET /oauth-config`, `/authorize`, `/callback`, `POST /credentials` (Discord), `PostgresCredentialProvider` + auto-refresh, et `DELETE` (révocation).
