# Milestone 2 — Minimum Viable Product (W+4)

This folder gathers the operational documentation for **Milestone 2 (MVP)** along with its official checklist.

## Milestone 2 Documents
- [Reproducible Deployment Guide (Docker & APK)](./guide-deploiement.md)
- [Technical Documentation — Local Authentication (`MVP-07`)](./authentification-mvp07.md)
- [Technical Documentation — External Services OAuth2, API Keys & Encryption (`MVP-09` / `SEC-CRYPTO`)](./services-oauth2-mvp09.md)
- [End-to-End Tests — Playwright Suite](./tests-e2e-playwright.md)
- [CI/CD & GitHub Governance](../documentation_ci.md)
- [CI Security Incident — Back-end Trivy Audit (58 CVEs)](./incident-trivy-cve-backend.md)
- [Conflict Resolution — Art Direction & Brand Guidelines (Solar)](./gestion-conflit-charte-graphique.md)
- [Plan Changes & Pivots Tracking (MVP)](./suivi-pivots.md)
- [Security Evidence Dossier (`SEC-*`)](../milestone-3/dossier-security-evidence.md)

## Checklist — Milestone 2 (W+4)
- [ ] Reproducibly deployable product (`docker compose up` + Android APK)
- [ ] 1 end-to-end working workflow: 1 Trigger + ≥ 2 REActions + 1 Condition
- [ ] Initial technical documentation + OpenAPI v3 served on all MVP endpoints
- [ ] Observable progress on ≥ 1/3 of catalog points (≥ 3 pts)
- [ ] Active CI/CD on every PR/commit (linter + tests + build) + analysis of plan changes
