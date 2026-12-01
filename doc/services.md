# 🔌 Services, Actions & REActions (S ≥ 5, A+R ≥ 10)

| Service | Auth | Actions prévues (A) | REActions prévues (R) | Nb A+R | Web | Mobile | Cas d'usage concret |
|---|---|---|---|---|---|---|---|
| Jenkins | Webhook / Autre | Build terminé (SUCCESS / FAILURE), Déploiement démarré | Déclencher un job / build Jenkins | 3 | ✅ | ✅ | Lancer un build Jenkins à chaque PR GitHub et router le statut (échec -> alerte Discord + Issue GitHub + fiche Notion + mail ; succès -> notif + Calendar). |
| Notion | OAuth2 | Nouvelle page / tâche créée dans une base Notion | Créer une page / entrée dans une base Notion | 2 | ✅ | ✅ | Archiver automatiquement chaque PR GitHub ou résultat de build Jenkins (rapport d'incident / release) dans la base Notion. |
| Discord | API Key | Nouveau message (préfixe/mot-clé) dans un salon | Envoyer un message / Embed dans un salon | 2 | ✅ | ✅ | Notifier instantanément l'équipe (#ops / #releases) sur un build Jenkins ou une PR GitHub, ou lancer un job depuis Discord. |
| GitHub | OAuth2 | Nouvelle Pull Request ouverte, Nouvelle Issue créée/labellisée | Créer une Issue, Commenter une PR / Issue | 4 | ✅ | ✅ | Déclencher un build Jenkins à l'ouverture d'une PR, ou ouvrir automatiquement une Issue en cas d'échec CI. |
| Google Workspace (Gmail / Calendar) | OAuth2 | Nouveau mail reçu (filtre expéditeur/sujet) | Envoyer un mail (Gmail), Créer un événement/rappel (Google Calendar) | 3 | ✅ | ✅ | Envoyer un mail récapitulatif ou planifier un créneau de review/release dans Google Calendar après un build Jenkins ou une PR GitHub. |

---

## Fiches détaillées par Service

### Google Workspace (Gmail / Calendar)

## 🔐 Authentification & Sécurité
- **Type** : OAuth2 (Authorization Code + `refresh_token`), utilisable aussi en **OIDC** pour la connexion utilisateur.
- **Scopes minimaux** : `gmail.readonly`, `gmail.send`, `calendar.events`.
- **Stockage** : `access_token` et `refresh_token` chiffrés au repos en **AES-256-GCM** (`SEC-CRYPTO`) dans PostgreSQL.
## ⚡ Actions (Triggers)
- **\`gmail.new_email\` (Polling)** : interroge `GET /gmail/v1/users/me/messages` avec filtre optionnel (`from`, `subject`). Déduplication via `message_id` stocké en base/Redis.
- **Clés publiées** : `{{ trigger.message_id }}`, `{{ trigger.from }}`, `{{ trigger.subject }}`, `{{ trigger.snippet }}`, `{{ trigger.received_at }}`.
## 🎯 REActions
- **\`gmail.send_email\`** (`POST /gmail/v1/users/me/messages/send`) : paramètres `to`, `subject`, `body` (avec interpolation `{{ ... }}`).
- **\`calendar.create_event\`** (`POST /calendar/v3/calendars/primary/events`) : paramètres `summary`, `description`, `start_time`, `end_time`.
## 💡 Cas d'usage concret
En fin de workflow CI/CD (**Jenkins**), envoyer un mail d'alerte via **Gmail** si le build échoue, ou planifier automatiquement un créneau de review/release dans **Google Calendar** si le build réussit.

---

### GitHub

## 🔐 Authentification & Sécurité
- **Type** : OAuth2 (Authorization Code), utilisable aussi en **OIDC / OAuth Login** côté client.
- **Scopes minimaux** : `repo` (ou `public_repo`), `read:user`.
- **Webhooks** : vérification stricte de la signature `X-Hub-Signature-256` (HMAC-SHA256) sur l'endpoint `POST /webhooks/github`.
## ⚡ Actions (Triggers)
- **\`github.pull_request_opened\` (Webhook + fallback Polling)** : déclenché à l'ouverture ou synchronisation d'une PR (`GET /repos/{owner}/{repo}/pulls`). Déduplication par `delivery_id` / `pr_id + head_sha`.
- **\`github.issue_created\` (Webhook + fallback Polling)** : déclenché à la création ou labellisation d'une Issue.
- **Clés publiées** : `{{ trigger.repo }}`, `{{ trigger.number }}`, `{{ trigger.title }}`, `{{ trigger.author }}`, `{{ trigger.branch }}`, `{{ trigger.url }}`.
## 🎯 REActions
- **\`github.create_issue\`** (`POST /repos/{owner}/{repo}/issues`) : paramètres `owner`, `repo`, `title`, `body`, `labels`.
- **\`github.comment_pr_or_issue\`** (`POST /repos/{owner}/{repo}/issues/{number}/comments`) : paramètres `owner`, `repo`, `number`, `body`.
## 💡 Cas d'usage concret
À chaque nouvelle PR ouverte sur **GitHub**, déclencher un build **Jenkins**, créer une fiche de review dans **Notion** et notifier **Discord**. En cas d'échec du build Jenkins, ouvrir automatiquement une Issue `[CI] Build failed` sur GitHub.

---

### Notion

## 🔐 Authentification & Sécurité
- **Type** : OAuth2 (Notion Public Integration, `Authorization Code` + `Basic` client credentials).
- **Stockage** : `access_token` et `workspace_id` chiffrés au repos en **AES-256-GCM** (`SEC-CRYPTO`).
## ⚡ Actions (Triggers)
- **\`notion.new_database_item\` (Polling)** : interroge `POST /v1/databases/{database_id}/query` trié par `created_time` descendant. Déduplication par `page_id` + `created_time`.
- **Clés publiées** : `{{ trigger.page_id }}`, `{{ trigger.title }}`, `{{ trigger.status }}`, `{{ trigger.url }}`, `{{ trigger.created_at }}`.
## 🎯 REActions
- **\`notion.create_database_item\`** (`POST /v1/pages`) : paramètres `database_id`, `title`, `status`, `content` (supportant l'interpolation `{{ trigger.* }}`).
## 💡 Cas d'usage concret
Archiver automatiquement chaque résultat de build **Jenkins** (fiche d'incident en cas d'échec, journal de release en cas de succès) ou chaque nouvelle PR **GitHub** dans une base de données Notion.

---

### Discord

## 🔐 Authentification & Sécurité
- **Type** : Bot Token (`API Key`) / Webhook URL chiffrés au repos (**AES-256-GCM**), avec possibilité de liaison OAuth2 pour identifier le serveur/utilisateur.
- **Permissions minimales** : `Send Messages`, `Embed Links`, `Read Message History` sur les salons autorisés.
## ⚡ Actions (Triggers)
- **\`discord.new_message\` (Polling / Gateway)** : détecte un nouveau message dans un `channel_id` correspondant à un préfixe/mot-clé (ex. `!deploy`, `!build`). Déduplication par `message_id`.
- **Clés publiées** : `{{ trigger.message_id }}`, `{{ trigger.content }}`, `{{ trigger.author }}`, `{{ trigger.channel_id }}`, `{{ trigger.created_at }}`.
## 🎯 REActions
- **\`discord.send_message\`** (`POST /api/v10/channels/{channel_id}/messages`) : paramètres `channel_id`, `content`, `embed_title`, `embed_color` (supportant l'interpolation `{{ ... }}`).
## 💡 Cas d'usage concret
**ChatOps & Alerting** : envoyer un Embed rouge dans `#ops` lorsqu'un build **Jenkins** échoue (ou vert dans `#releases` en cas de succès), et permettre de déclencher un job Jenkins depuis Discord avec `!deploy`.

---

### Jenkins

## 🔐 Authentification & Sécurité
- **Type** : `API Token` Jenkins (`username:api_token` en Basic Auth) pour les REActions + secret partagé / token sur le webhook entrant `POST /webhooks/jenkins` pour les Actions.
- **Sécurité réseau (\`SEC-SSRF\`)** : validation stricte de l'URL du serveur Jenkins configurée (blocage des plages privées non autorisées / metadata cloud).
## ⚡ Actions (Triggers)
- **\`jenkins.build_finished\` (Webhook / Polling)** : déclenché à la fin d'un job (`SUCCESS`, `FAILURE`, `ABORTED`) via plugin Notification/Webhook ou polling `GET /job/{job_name}/lastBuild/api/json`. Déduplication par `job_name + build_number`.
- **\`jenkins.deployment_started\` (Webhook / Polling)** : déclenché au démarrage d'un job de déploiement.
- **Clés publiées** : `{{ trigger.job_name }}`, `{{ trigger.build_number }}`, `{{ trigger.status }}`, `{{ trigger.branch }}`, `{{ trigger.build_url }}`.
## 🎯 REActions
- **\`jenkins.trigger_build\`** (`POST /job/{job_name}/build` ou `/buildWithParameters`) : paramètres `job_name`, `branch` / `parameters` (avec gestion du Crumb CSRF Jenkins).
## 💡 Cas d'usage concret (Workflow phare à 4 REActions)
Quand `jenkins.build_finished` se déclenche : si `{{ trigger.status }} == "FAILURE"` → alerte **Discord** `#ops` + création d'Issue **GitHub** + fiche d'incident **Notion** + mail **Gmail** ; sinon → notification **Discord** `#releases` + log **Notion** + jalon **Google Calendar**.

---

