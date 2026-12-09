# Documentation Technique — Authentification Locale (`MVP-07`)

Ce document décrit l'architecture, la sécurité, les endpoints et l'intégration du système d'authentification locale du back-end **AREA** (`mercury-api`).

---

## 1. Vue d'ensemble & Choix Techniques

L'authentification combine des **JWT courts (stateless)** pour les appels API Web/Mobile et des **Refresh Tokens stockés en base (révocables)** pour le contrôle des sessions :

| Composant | Choix technique | Durée / Paramètre | Justification |
|---|---|---|---|
| **Hash mot de passe** | **Argon2id** (`argon2-cffi`) | Paramètres OWASP par défaut + `check_needs_rehash()` | Résistant aux attaques GPU/ASIC, aucun mot de passe stocké en clair |
| **Access Token** | **JWT signé `HS256`** (`PyJWT`) | **15 minutes** (`900 s`) | Compatible Web (React) + Mobile (Flutter), vérification stateless rapide via `JWT_SECRET` |
| **Refresh Token** | Token opaque (`secrets.token_urlsafe(32)`) | **7 jours**, **rotation** à chaque `/refresh` | Stocké **hashé en SHA-256** dans `user_sessions`, révocable par appareil (`/logout`) |
| **Confirmation email** | Token opaque à **usage unique** | **24 heures**, invalidé si `/resend-verification` | Stocké **hashé en SHA-256** dans `email_verification_tokens` |
| **Envoi d'emails** | `smtplib` (stdlib Python) | **Mailpit** (`mailpit:1025`) en local / SMTP TLS en prod | Zéro dépendance externe supplémentaire, captures locales sur `http://localhost:8025` |

---

## 2. Cycle de Vie Complet (Diagramme de Séquence)

```mermaid
sequenceDiagram
    actor User as Utilisateur (Web / Mobile)
    participant API as mercury-api (FastAPI)
    participant DB as mercury-postgres
    participant Mail as mercury-mailpit / SMTP

    User->>API: POST /api/v1/auth/register (name, email, password)
    API->>DB: INSERT users (is_verified=false, password_hash=Argon2id)
    API->>DB: INSERT email_verification_tokens (token_hash=SHA-256, exp=24h)
    API->>Mail: Envoi email avec lien /verify-email?token=RAW_TOKEN
    API-->>User: 201 Created

    User->>API: POST /api/v1/auth/verify (token=RAW_TOKEN)
    API->>DB: Vérifie token_hash, used_at IS NULL, expires_at > now
    API->>DB: UPDATE users SET is_verified=true & used_at=now
    API-->>User: 200 OK

    User->>API: POST /api/v1/auth/login (email, password)
    API->>DB: Vérifie Argon2id + is_active + is_verified
    API->>DB: INSERT user_sessions (refresh_token_hash=SHA-256, exp=7j)
    API-->>User: 200 OK (access_token JWT + refresh_token)

    User->>API: GET /api/v1/auth/me (Authorization: Bearer JWT)
    API->>DB: Charge User actif par user_id (claim sub)
    API-->>User: 200 OK (UserProfileResponse)

    User->>API: POST /api/v1/auth/refresh (refresh_token)
    API->>DB: Révoque ancienne session + crée nouvelle session (rotation)
    API-->>User: 200 OK (nouveau JWT + nouveau refresh_token)

    User->>API: POST /api/v1/auth/logout (refresh_token)
    API->>DB: UPDATE user_sessions SET revoked_at=now
    API-->>User: 200 OK
```

---

## 3. Architecture du Code (`backend/src/auth/`)

| Fichier | Responsabilité |
|---|---|
| `backend/src/auth/config.py` | `AuthSettings` (`pydantic-settings`) : charge `JWT_SECRET` (**fail-fast**, refuse le placeholder `[PUT_JWT_SECRET_HERE]`), durées d'expiration et paramètres SMTP optionnels |
| `backend/src/auth/security.py` | Primitives cryptographiques : `hash_password`, `verify_password`, `generate_opaque_token`, `hash_token` (SHA-256), `create_access_token`, `decode_access_token` |
| `backend/src/auth/repository.py` | `AuthRepository` : requêtes PostgreSQL SQLAlchemy async sur `users`, `email_verification_tokens` et `user_sessions` |
| `backend/src/auth/dependencies.py` | Dépendance FastAPI réutilisable `get_current_user` (`HTTPBearer` → validation JWT → chargement `User` actif) |
| `backend/src/auth/email.py` | `EmailSender` : envoi SMTP (FR/EN) avec lien de confirmation, fallback propre sans fuite de secrets si `SMTP_HOST` absent |
| `backend/src/schemas/auth.py` | Contrats Pydantic : `RegisterRequest`, `VerifyEmailRequest`, `ResendVerificationRequest`, `LoginRequest`, `RefreshRequest`, `LogoutRequest`, `TokenResponse`, `UserProfileResponse` |
| `backend/src/routes/auth.py` | Implémentation des 6 routes locales `/api/v1/auth/*` (plus le stub `/oidc/{provider}` réservé à `MVP-08`) |

---

## 4. Contrat des Endpoints (`/api/v1/auth`)

| Méthode & Route | Auth requise | Body JSON | Codes HTTP |
|---|---|---|---|
| `POST /api/v1/auth/register` | Non | `{name, email, password, locale}` | `201` créé, `409` email déjà pris, `422` validation |
| `POST /api/v1/auth/verify` | Non | `{token}` | `200` vérifié, `400` token invalide/expiré/déjà utilisé |
| `POST /api/v1/auth/resend-verification` | Non | `{email}` | `200` toujours générique (anti-énumération) ; invalide les anciens tokens et renvoie un lien si compte non vérifié |
| `POST /api/v1/auth/login` | Non | `{email, password}` | `200` (`TokenResponse`), `401` identifiants invalides, `403` compte non vérifié ou désactivé |
| `POST /api/v1/auth/refresh` | Non | `{refresh_token}` | `200` (nouvelle paire + rotation), `401` token invalide/révoqué/expiré |
| `GET /api/v1/auth/me` | **Bearer JWT** | — | `200` (`UserProfileResponse`), `401` token absent/invalide/expiré ou compte inactif |
| `POST /api/v1/auth/logout` | Non | `{refresh_token}` | `200` (idempotent, révoque la session en BDD) |

---

## 5. Guide d'Intégration Front-end (Web React & Mobile Flutter)

1. **Page de confirmation email (Web)** :
   - Créer une route front **`/verify-email`**.
   - Lire le paramètre `?token=...` dans l'URL et envoyer automatiquement `POST /api/v1/auth/verify` avec `{"token": "..."}`.
   - En cas de `400` (lien expiré), proposer un bouton appelant `POST /api/v1/auth/resend-verification` avec `{"email": "..."}`.
2. **Appels authentifiés** :
   - Ajouter le header `Authorization: Bearer <access_token>` sur toutes les routes protégées (`/me`, `/workflows`, `/services`, etc.).
3. **Renouvellement automatique** :
   - Sur réception d'un `401` (JWT expiré après 15 min), appeler `POST /api/v1/auth/refresh` avec le `refresh_token` stocké, puis **remplacer les deux tokens** (rotation obligatoire : l'ancien `refresh_token` est immédiatement révoqué).
4. **Déconnexion** :
   - Appeler `POST /api/v1/auth/logout` avec `{"refresh_token": "..."}` puis supprimer les tokens du stockage local.

---

## 6. Sécurité & Conformité (`SYS-SECRETS`)

- **Zéro secret en clair en base de données** :
  - `users.password_hash` stocke un hash Argon2id (`$argon2id$...`).
  - `email_verification_tokens.token_hash` et `user_sessions.refresh_token_hash` stockent uniquement le digest SHA-256.
- **Zéro secret dans les logs** : aucun mot de passe, JWT, refresh token ou token de vérification n'est jamais écrit dans les logs.
- **Politique *Fail-Fast*** : `AuthSettings` bloque le démarrage si `JWT_SECRET` est vide ou vaut `[PUT_JWT_SECRET_HERE]`.
- **Anti-énumération** :
  - `/login` renvoie le même message générique (`"Invalid email or password."`) que l'email existe ou non.
  - `/resend-verification` renvoie toujours `200 OK` quel que soit l'état du compte.
- **Rotation des Refresh Tokens** : chaque appel à `/refresh` marque l'ancienne session `revoked_at = now()` ; toute tentative de réutilisation d'un ancien token échoue en `401`.

---

## 7. Variables d'Environnement

| Variable | Obligatoire | Valeur par défaut (Docker dev) | Description |
|---|---|---|---|
| `JWT_SECRET` | **Oui** | *(aucune — fail-fast)* | Clé secrète de signature HS256 des JWT |
| `SMTP_HOST` | Non | `mailpit` | Hôte SMTP (`mailpit` en local, serveur SMTP externe en prod) |
| `SMTP_PORT` | Non | `1025` | Port SMTP (`1025` Mailpit, `587` STARTTLS en prod) |
| `SMTP_USE_TLS` | Non | `false` | Active STARTTLS (`true` en prod) |
| `SMTP_FROM` | Non | `no-reply@area.local` | Adresse expéditrice |
| `SMTP_USER` / `SMTP_PASSWORD` | Non | *(vides)* | Identifiants SMTP (inutiles avec Mailpit) |
| `APP_BASE_URL` | Non | `http://localhost:8081` | URL de base utilisée pour construire le lien `/verify-email?token=...` |

---

## 8. Tests

### Tests automatisés (`pytest` / CI **JamesWebb**)
```bash
cd backend && pytest -v tests/test_auth.py
```
Couvre la validation `AuthSettings`, Argon2id, SHA-256, JWT (valide, mauvaise signature, expiré), le cycle complet `register → verify → login → me → refresh → logout` et `resend-verification` sans dépendre d'un serveur PostgreSQL externe.

### Test manuel rapide avec Mailpit
1. Démarrer la stack back-end : `docker compose up -d --build postgres redis mailpit api`
2. Appeler `POST http://localhost:8080/api/v1/auth/register`
3. Ouvrir **`http://localhost:8025`** (Mailpit) pour récupérer le token dans le mail de confirmation
4. Enchaîner `/verify` → `/login` → `/me` → `/refresh` → `/logout`
