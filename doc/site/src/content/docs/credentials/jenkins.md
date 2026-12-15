---
title: Jenkins Credentials
description: How to connect one or more Jenkins instances to AREA using an Instance URL, Username, and Jenkins API Token.
---

Use these credentials to authenticate **Jenkins** Actions (`build_finished`, `build_failed`, `build_unstable`, `build_started`, `deployment_started`) and REActions (`trigger_job`, `stop_build`, `get_build_log`, `disable_job`, `enable_job`).

## Prerequisites

- A reachable Jenkins instance (`https://jenkins.example.com`)
- A Jenkins user account with permissions to read/build the target jobs

## Step-by-step setup

1. Log in to your Jenkins instance.
2. Click your **username** in the top-right corner, then click **Configure** (or **Security** on newer Jenkins versions).
3. Under **API Token**, click **Add new Token**, give it a name (e.g. `AREA`), and click **Generate**.
4. Copy the generated API token immediately (Jenkins will not show it again).
5. In AREA, go to **Services → + Nouvelle connexion → Jenkins** and fill in:
   - **Nom de la connexion**: e.g. `Jenkins Prod`
   - **URL de l'instance Jenkins**: e.g. `https://jenkins.crabecorp.fr` (without trailing `/job/...`)
   - **Nom d'utilisateur Jenkins**: your Jenkins login username (e.g. `admin`)
   - **API Token Jenkins**: the token you just generated
6. Click **Enregistrer**, then click **Tester** to verify connectivity (`/api/json`).

## Using Folders / Multi-branch Jobs

When configuring a Jenkins node in the Studio, pass the folder path separated by `/`:

- Top-level job: `deploy_job`
- Job inside a folder `TEST`: `TEST/deploy_job`

AREA automatically resolves folder paths to `/job/TEST/job/deploy_job/`.

## Troubleshooting

- **`401 Unauthorized`**: Double-check that **Nom d'utilisateur** matches the exact Jenkins user ID (not display name) and that the API Token was not revoked.
- **`403 No valid crumb`**: Jenkins API Tokens bypass CSRF crumbs automatically; this error only happens if you pasted your account password instead of an **API Token**.
