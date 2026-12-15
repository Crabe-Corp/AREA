---
title: Notion Credentials
description: How to connect Notion to AREA using an Internal Integration Secret or OAuth2.
---

Use these credentials to authenticate **Notion** nodes in AREA (creating pages, archiving invoices/tickets, updating databases).

## Option 1 — Internal Integration Secret (Fastest)

1. Open [notion.so/my-integrations](https://www.notion.so/my-integrations) and click **New integration**.
2. Give it a name (e.g. `AREA`), select your workspace, and click **Save**.
3. Copy the **Internal Integration Secret** (`ntn_…` or `secret_…`).
4. **Important**: Open the target Notion page or database → click `•••` (top-right) → **Connections → Connect to** → select your `AREA` integration.
5. In AREA, go to **Services → + Nouvelle connexion → Notion**, paste the secret, and click **Enregistrer**.

## Option 2 — OAuth2

If your AREA instance administrator configured a public Notion OAuth2 app in **Paramètres OAuth2 avancés (Admin)**, you can click **Connecter** directly on the Notion card in the **Catalogue des services**.

## Troubleshooting

- **`404 object_not_found`**: Even with a valid secret, Notion hides pages until you explicitly share the page/database with your integration via `••• → Connections`.
