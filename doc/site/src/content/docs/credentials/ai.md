---
title: AI (LLM) Credentials
description: Bring Your Own Key (BYOK) guide for connecting Google Gemini, Claude (Anthropic), ChatGPT (OpenAI), or OpenAI-compatible providers to AREA AI nodes.
---

AREA AI nodes (`ai.generate`, `ai.classify`) use a strict **Bring Your Own Key (BYOK)** model: every user supplies their own LLM API key(s), encrypted with AES-256-GCM. You can save multiple profiles (e.g. `Gemini Perso`, `Claude Work`, `Groq Fast`) and choose which model each AI node uses.

## Supported Providers

| Provider | Where to get your API Key | Example Default Model |
| :--- | :--- | :--- |
| **Google Gemini** | [Google AI Studio — API Keys](https://aistudio.google.com/app/apikey) | `gemini-2.5-flash` |
| **Claude (Anthropic)** | [Anthropic Console — API Keys](https://console.anthropic.com/settings/keys) | `claude-sonnet-4-5-20250929` |
| **ChatGPT (OpenAI)** | [OpenAI Platform — API Keys](https://platform.openai.com/api-keys) | `gpt-4o-mini` |
| **OpenAI-compatible** | Groq, Mistral, OpenRouter, Together, or local Ollama | `llama-3.3-70b-versatile` |

## Step-by-step setup

1. Generate an API key from your chosen provider's dashboard.
2. In AREA, go to **Services → + Nouvelle connexion → AI (LLM)**.
3. Fill in:
   - **Nom de la connexion**: e.g. `Gemini Perso` or `Claude Work`
   - **Fournisseur LLM**: select your provider
   - **Clé API personnelle**: paste your key (`AIza…`, `sk-ant-…`, `sk-…`)
   - **Modèle par défaut (optionnel)**: e.g. `gemini-2.5-flash`
   - **URL de base API (optionnel)**: only required for `OpenAI-compatible` providers (e.g. `https://api.groq.com/openai/v1`)
4. Click **Enregistrer**, then click **Tester** to validate your key.

## Troubleshooting

- **`429 Quota exceeded`**: Your provider account has hit its rate limit or billing quota. Switch the node to another saved AI credential or check your provider billing dashboard.
- **`401 Invalid API key`**: Verify there are no leading/trailing spaces and that the key matches the selected provider.
