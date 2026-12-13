# Milestone 2 — Minimum Viable Product (W+4)

Ce dossier regroupe la documentation opérationnelle du **Milestone 2 (MVP)** ainsi que sa checklist officielle.

<<<<<<< Updated upstream
## Documents du Milestone 2
- [Guide de Déploiement Reproductible (Docker & APK)](./guide-deploiement.md)
- [Documentation Technique — Authentification Locale (`MVP-07`)](./authentification-mvp07.md)
- [Documentation CI/CD & Gouvernance GitHub](../documentation_ci.md)
- [Incident Sécurité CI — Audit Trivy Back-end (58 CVE)](./incident-trivy-cve-backend.md)
- [Suivi des Changements de Plan & Pivots (MVP)](./suivi-pivots.md)
- [Dossier Security Evidence (`SEC-*`)](../milestone-3/dossier-security-evidence.md)
=======
## Milestone 2 Documents
- [Reproducible Deployment Guide (Docker & APK)](./guide-deploiement.md)
- [Technical Documentation — Local Authentication (`MVP-07`)](./authentification-mvp07.md)
- [Technical Documentation — External Services OAuth2, API Keys & Encryption (`MVP-09` / `SEC-CRYPTO`)](./services-oauth2-mvp09.md)
- [CI/CD & GitHub Governance](../documentation_ci.md)
- [CI Security Incident — Back-end Trivy Audit (58 CVEs)](./incident-trivy-cve-backend.md)
- [Plan Changes & Pivots Tracking (MVP)](./suivi-pivots.md)
- [Security Evidence Dossier (`SEC-*`)](../milestone-3/dossier-security-evidence.md)
>>>>>>> Stashed changes

## Checklist — Milestone 2 (W+4)
- [ ] Produit déployable de manière reproductible (`docker compose up` + APK Android)
- [ ] 1 workflow E2E fonctionnel : 1 Trigger + ≥ 2 REActions + 1 Condition
- [ ] 1ère documentation technique + OpenAPI v3 servie sur tous les endpoints MVP
- [ ] Progrès observables sur ≥ 1/3 des points catalogue (≥ 3 pts)
- [ ] CI/CD actif sur chaque PR/commit (linter + tests + build) + analyse des changements de plan
