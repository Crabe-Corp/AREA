---
title: Credentials Overview
description: How named multi-credentials work in AREA — encryption, per-node selection, and supported services.
---

AREA uses **named multi-credentials** (inspired by n8n) so you can connect **multiple accounts per service** (for example `Webhook #deploys` and `Bot Modération` on Discord, or `Gemini Perso` and `Claude Work` on AI) and pick which credential each node uses directly inside the Workflow Studio.

## Security & Storage

- Every secret (API tokens, PATs, webhooks, OAuth2 tokens) is encrypted at rest using **AES-256-GCM** with a per-row random nonce before being written to PostgreSQL.
- Secrets are **never returned** in API responses (`GET /api/v1/credentials` returns only the label, service, safe non-secret metadata, and field names).
- Every credential is strictly scoped to its owner (`user_id == current_user.id`) with anti-IDOR checks on every read, update, delete, test, and workflow execution.

## Available Credential Guides

| Service | Authentication Method(s) | Guide |
| :--- | :--- | :--- |
| **GitHub** | Personal Access Token (PAT — recommended) or OAuth2 | [GitHub Credentials](/AREA/credentials/github/) |
| **Discord** | Discord Webhook (sending) **or** Discord Bot Token (listening & bot actions) | [Discord Credentials](/AREA/credentials/discord/) |
| **Jenkins** | Instance URL + Username + Jenkins API Token | [Jenkins Credentials](/AREA/credentials/jenkins/) |
| **AI (LLM)** | BYOK API Key (Gemini, Claude, ChatGPT, OpenAI-compatible) | [AI (LLM) Credentials](/AREA/credentials/ai/) |
| **Google Workspace** | OAuth2 (Gmail & Google Calendar) | [Google Credentials](/AREA/credentials/google/) |
| **Notion** | Internal Integration Secret or OAuth2 | [Notion Credentials](/AREA/credentials/notion/) |
| **Cron Scheduler** | Built-in — no credentials required | Ready to use in Studio |

## Using Credentials in the Studio

1. Open **Services → + Nouvelle connexion** (or click **+ Nouveau** directly inside any node in the Studio).
2. Give the credential a recognizable name (e.g. `Jenkins Prod` or `Webhook #ops`).
3. Click **Tester** to verify live connectivity against the service.
4. Select that credential in the **Credential** dropdown of your Trigger or REAction node.
