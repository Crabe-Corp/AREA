---
title: Google Workspace Credentials
description: How to connect Google Workspace (Gmail & Google Calendar) via OAuth2 in AREA.
---

Google Workspace nodes (Gmail & Google Calendar) use **OAuth2** authentication.

## Connecting Your Account

1. Go to **Services → Catalogue des services → Google Workspace**.
2. Click **Connecter**.
3. Sign in with your Google account and approve the requested Gmail / Calendar permissions.
4. Once redirected back to AREA, your Google connection appears in **Mes connexions**.

## Admin Setup (Self-Hosted Instances)

If you are running your own AREA instance, configure the Google OAuth2 application once via **Services → Paramètres OAuth2 avancés (Admin) → Configurer Google Workspace**:

1. Open the [Google Cloud Console](https://console.cloud.google.com/apis/credentials).
2. Enable the **Gmail API** and **Google Calendar API**.
3. Create an **OAuth 2.0 Client ID** (Web application) and add your AREA callback URL as an **Authorized redirect URI**.
4. Paste the **Client ID** and **Client Secret** in AREA's Admin OAuth2 panel.
