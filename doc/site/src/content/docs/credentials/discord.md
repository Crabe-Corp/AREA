---
title: Discord Credentials
description: How to configure a Discord Webhook (for sending messages) or a Discord Bot Token (for listening to channels and bot actions) in AREA.
---

Discord supports **two distinct connection types** in AREA. Choose the one that matches the nodes you want to use:

| Connection Type | Best for | Required Field |
| :--- | :--- | :--- |
| **Discord Webhook** | Sending notifications to a specific channel (`send_message`) | `Webhook URL` |
| **Discord Bot** | Listening to new messages (`new_message` trigger) & advanced bot actions | `Bot Token` |

:::note[Two separate credentials]
A Discord Webhook and a Discord Bot are independent objects in Discord. In AREA, create **one credential per Webhook** (e.g. `Webhook #deploys`, `Webhook #alerts`) and **separate Bot credentials** (e.g. `Bot Support`) so you can pick the exact target in each Studio node.
:::

---

## Option 1 — Discord Webhook (Sending messages)

Use a Webhook when you only need to **post messages** into a Discord channel (e.g. CI/CD alerts from Jenkins or GitHub).

### Step-by-step setup

1. In Discord, open the **Settings (⚙)** of the target text channel.
2. Go to **Integrations → Webhooks**.
3. Click **New Webhook**, give it a name (e.g. `AREA Bot`), and verify the target channel.
4. Click **Copy Webhook URL** (`https://discord.com/api/webhooks/…`).
5. In AREA, go to **Services → + Nouvelle connexion → Discord**.
6. Select **Webhook (envoi)**, name the connection (e.g. `Webhook #deploys`), paste the URL, and click **Enregistrer**.

---

## Option 2 — Discord Bot (Listening & Bot Actions)

Use a Bot Token when your workflow needs to **listen to channel messages** (`new_message` trigger) or interact across multiple channels.

### Step-by-step setup

1. Open the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Go to the **Bot** tab on the left menu:
   - Click **Reset Token** and copy your **Bot Token**.
   - Scroll down to **Privileged Gateway Intents** and enable **Message Content Intent** (required to read message text).
3. Invite the bot to your server:
   - Go to **OAuth2 → URL Generator**.
   - Check the `bot` scope.
   - Under **Bot Permissions**, check `View Channels`, `Send Messages`, and `Read Message History`.
   - Open the generated URL in your browser and authorize the bot on your server.
4. In AREA, go to **Services → + Nouvelle connexion → Discord**.
5. Select **Bot Discord (écoute + actions)**, name the connection (e.g. `Bot Ops`), paste the Bot Token, and click **Enregistrer**.

---

## Troubleshooting

- **Bot cannot read message content**: Make sure **Message Content Intent** is toggled ON in the Discord Developer Portal → **Bot** tab.
- **`403 Missing Access`**: Verify the bot has been invited to the server and has `View Channels` + `Read Message History` permissions in the target channel.
