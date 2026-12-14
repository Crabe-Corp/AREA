---
title: GitHub Credentials
description: Step-by-step guide to configure a GitHub Personal Access Token (PAT) or OAuth2 connection for AREA Studio nodes.
---

Use these credentials to authenticate all **GitHub** Trigger and REAction nodes in AREA (`new_issue`, `new_pull_request`, `create_issue`, `add_comment`, etc.).

## Supported Authentication Methods

| Method | Recommended for | Notes |
| :--- | :--- | :--- |
| **Personal Access Token (PAT)** | **All Studio nodes (recommended)** | Grants full access to private/public repositories, issues, PRs, and webhooks without configuring an OAuth App. |
| **OAuth2** | Basic account linking | Requires an Admin-configured GitHub OAuth App (`Client ID` / `Client Secret`). |

:::tip[Why PAT is recommended]
To use all GitHub Trigger and REAction nodes in the Studio (creating issues, commenting on PRs, polling private repos), a **Personal Access Token (PAT)** with `repo` and `read:user` scopes is the fastest and most reliable option.
:::

---

## Using a Personal Access Token (PAT)

### Prerequisites
- A [GitHub](https://github.com) account with access to the target repositories.

### Step-by-step setup

1. Open **GitHub → Settings → Developer settings → Personal access tokens**:
   - **Classic token (simplest)**: go to [github.com/settings/tokens](https://github.com/settings/tokens) → **Generate new token (classic)**.
   - **Fine-grained token**: go to [github.com/settings/personal-access-tokens/new](https://github.com/settings/personal-access-tokens/new) and select the specific repositories.
2. Give your token a descriptive note (e.g. `AREA Automation`) and choose an expiration date.
3. Select the required scopes:
   - **Classic token**:
     - `repo` — full control of private & public repositories (required for issues, PRs, comments, and webhooks)
     - `read:user` — verify your GitHub identity when clicking **Tester**
   - **Fine-grained token**:
     - **Issues**: Read and write
     - **Pull requests**: Read and write
     - **Metadata**: Read-only (selected automatically)
4. Click **Generate token** and copy the token immediately (`ghp_…` or `github_pat_…`).
5. In AREA, go to **Services → + Nouvelle connexion → GitHub**, paste the token into **Personal Access Token (PAT)**, name your connection (e.g. `GitHub PAT Crabe-Corp`), and click **Enregistrer**.
6. Click **Tester** on the saved connection to verify that GitHub accepts the token.

---

## Troubleshooting

- **`401 Bad credentials`**: The token has expired or was revoked. Generate a new PAT and click **Modifier** on your AREA connection to rotate it.
- **`403 Resource not accessible` / `404 Not Found` on a private repo**: Your token is missing the `repo` scope (or, for fine-grained tokens, the repository wasn't selected in *Repository access*).
