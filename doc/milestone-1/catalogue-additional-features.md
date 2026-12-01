# Additional Features Catalog — Points & Validation Criteria

> **Official source**: `area-additional_features.pdf` (`v6.4.0`) & `area-project.pdf`.
> **Quota reminder (****`M = 4`****)**: A total of **D ≥ 8 points** must be selected.
> **Golden rule**: A feature only awards its points **if ALL of its acceptance criteria are observable live**. For any `SEC-*` feature, a reproducible evidence sheet (`area-security_evidence.pdf`) is mandatory.
---
## Summary Table of the 24 Additional Features
<table header-row="true">
<colgroup>
<col>
<col width="127">
<col>
<col>
<col>
<col width="840">
</colgroup>
<tr>
<td>ID</td>
<td>To do?</td>
<td>Domain</td>
<td>Points (D)</td>
<td>Topic</td>
<td>What is needed to validate points (Official Criteria)</td>
</tr>
<tr>
<td>**AI-EVAL**</td>
<td>Yes (Medium)</td>
<td>AI</td>
<td>**2**</td>
<td>Model evaluation *(requires **`AI-NODE`**)*</td>
<td>Committed labeled dataset (≥ 15 examples) + provenance doc; reproducible command computing a metric; execution on the deterministic implementation as a stable control; ≥ 2 dated measurements showing evolution and identifying the model; doc linking need, implementation, metric, and limitations.</td>
</tr>
<tr>
<td>**AI-GUARD**</td>
<td>No</td>
<td>AI</td>
<td>**2**</td>
<td>Prompt injection defense</td>
<td>Committed corpus (≥ 20 attack payloads + expected effect) executed in 1 command proving declared keys remain intact; third-party content never treated as instruction; fixed/documented list of stripped PII categories; 3 planted identifiers absent from outbound request and restored byte-for-byte on output; log of blocked attempts (date + AREA); demonstrated on a deterministic implementation (no model).</td>
</tr>
<tr>
<td>**AI-MULTIMODAL**</td>
<td>Potentially</td>
<td>AI</td>
<td>**2**</td>
<td>Multimodal inputs</td>
<td>A node converts audio or image to text published via the standard `{{ node.key }}` mechanism and consumed by a downstream node; consistent data model; deterministic mode (same input → same text without model call); documented size/duration limits and explicit refusal if exceeded; unsupported format cleanly rejected without crashing the chain; documented and verifiable retention/storage policy.</td>
</tr>
<tr>
<td>**AI-NODE**</td>
<td>Yes (High)</td>
<td>AI</td>
<td>**3**</td>
<td>Autonomous AI node</td>
<td>AI node integrated into the standard workflow mechanism and `{{ key }}`; abstraction behind an interface with real + deterministic implementation (config switch); deterministic runs 100% reproducible offline; costs bounded by config (quotas, timeouts, size limits) with visible error; cache avoiding a 2nd outbound call on identical input; dry-run mode exposing the request without sending it; ≥ 2 documented use cases; published keys declared per instance (invalid reference rejected on save).</td>
</tr>
<tr>
<td>**AI-PROMPT**</td>
<td>Yes </td>
<td>AI</td>
<td>**1**</td>
<td>Prompt versioning</td>
<td>Prompts stored outside source code in a versioned artifact (version ID + date); version chosen by config with rollback without touching code; 1 command compares 2 versions side-by-side on ≥ 10 committed inputs (no model call, deterministic mode); ≥ 2 dated comparisons committed with their version IDs.</td>
</tr>
<tr>
<td>**AI-REVIEW**</td>
<td>Yes</td>
<td>AI</td>
<td>**2**</td>
<td>Human validation (HITL)</td>
<td>The node suspends execution (nothing downstream runs) and survives a server restart; Web lists pending validations, allows editing the value before approval (passed via `{{ key }}`) and resumes the chain; rejection ends the run in `rejected` state (distinct from `failed`); configurable timeout (tested at 1 min by the jury) leading to configured terminal state; Mobile lists pending reviews (Web-only action); demonstrated without model call (constant value).</td>
</tr>
<tr>
<td>**ENG-ADMIN**</td>
<td>Potentially</td>
<td>ENG</td>
<td>**2**</td>
<td>Administration area</td>
<td>Area protected by an admin role (denied to normal user); inspection and deactivation of users and services (deactivated user can no longer log in, AREAs of a deactivated service no longer trigger); inspection of a user's AREAs without exposing their third-party tokens; state-modifying admin actions audited (actor + timestamp); link to execution logs without duplication if `SYS-OBS` is taken.</td>
</tr>
<tr>
<td>**ENG-ADR**</td>
<td>Yes</td>
<td>ENG</td>
<td>**1**</td>
<td>Architecture decision records</td>
<td>≥ 3 significant ADRs committed (including 1 on the workflow engine), explaining why they deserve an ADR; each contains context, real alternatives (rejected *for this project*), decision, and consequences; dated with status (and replacement link if *superseded*); every group member can explain what the product would look like under a rejected alternative.</td>
</tr>
<tr>
<td>**ENG-ASYNC**</td>
<td>Yes (High)</td>
<td>ENG</td>
<td>**3**</td>
<td>Asynchronous execution</td>
<td>Workflow execution outside the HTTP request (immediate response); justified broker/queue; separate worker stoppable and restartable without losing pending jobs; third-party calls bounded by documented timeouts; worker capacity/concurrency configurable without modifying code.</td>
</tr>
<tr>
<td>**ENG-EXT**</td>
<td>No</td>
<td>ENG</td>
<td>**2**</td>
<td>Extensible connectors</td>
<td>Documented common interface (validation + execution); type registration at startup, isolated from the engine (zero third-party dynamic loading); commit of the latest node proving the engine was not modified; reproducible `HOWTOCONTRIBUTE.md` (the jury makes you add a trivial node during defense); new Action/REAction visible in `/about.json` without a 2nd hardcoded catalog.</td>
</tr>
<tr>
<td>**ENG-RETRY**</td>
<td>No (but nice to have)</td>
<td>ENG</td>
<td>**2**</td>
<td>Retries and idempotency</td>
<td>Bounded automatic retries with increasing backoff (announced before test); does not require a broker (`ENG-ASYNC` not required); idempotency protection on side-effect REAction (explained); exhausted jobs stored in an inspectable and replayable *dead-letter store*; jury resolves the outage and replays a dead-lettered job successfully; configurable policy (attempts/delays); explanation of the retry/persistence/idempotency link.</td>
</tr>
<tr>
<td>**ENG-TEMPLATES**</td>
<td>Yes (essential)</td>
<td>ENG</td>
<td>**3**</td>
<td>Shareable templates</td>
<td>Export of an AREA from Web into 1 portable file without any tokens/credentials; import by another user with binding to their own subscriptions; missing subscription reported by name (nothing created); tampered or invalid file rejected on import (nothing created); documented and versioned format (with backward compatibility policy).</td>
</tr>
<tr>
<td>**SEC-AUTH**</td>
<td>Yes</td>
<td>SEC</td>
<td>**2**</td>
<td>Authentication hardening</td>
<td>Exact allow-list of redirect URLs (close but invalid target rejected); unsolicited or replayed callback rejected (explanation); protection against OAuth2 code interception (PKCE, mechanism + limitations explained); same protections proven on **Mobile**; documented rate-limiting on login/register (dedicated HTTP status + `Retry-After` proven by attack loop replay); no permanent lockout of legitimate user; block logs (IP + time, **never the password**) + ≥ 2 documented attack indicators.</td>
</tr>
<tr>
<td>**SEC-CRYPTO**</td>
<td>Yes (High)</td>
<td>SEC</td>
<td>**2**</td>
<td>Encryption at rest</td>
<td>Proof of what a DB dump exposed before encryption; third-party tokens encrypted at rest with authenticated algorithm (AEAD, readable in DB in encrypted form); key outside code/repo/DB with documented provisioning; **0 tokens** (plaintext or encrypted) in logs of a full run; documented key rotation; 1-byte ciphertext tampering detected and rejected live.</td>
</tr>
<tr>
<td>**SEC-DEPS**</td>
<td>Yes </td>
<td>SEC</td>
<td>**1**</td>
<td>Dependency scanning</td>
<td>Automatic vulnerability scan on server **and both clients** on every contribution (CI, hook, or cron); blocking severity threshold proven in CI history or live; latest report accessible and most critical vulnerability explained; documented exceptions (justification + compensating controls); CVE monitoring process explained.</td>
</tr>
<tr>
<td>**SEC-GDPR**</td>
<td>No (but nice to have)</td>
<td>SEC</td>
<td>**2**</td>
<td>Personal data compliance</td>
<td>Committed personal data inventory (purpose, storage, retention); machine-readable export from Web client; account deletion erasing all personal data (except documented exceptions) and revoking/destroying OAuth2 tokens; execution log retention documented and technically enforced; deletion handling in backups documented.</td>
</tr>
<tr>
<td>**SEC-SSRF**</td>
<td></td>
<td>SEC</td>
<td>**2**</td>
<td>SSRF protection</td>
<td>Demonstration of the attack before protection on a controlled target; rejection of private, loopback, and reserved IPs (≥ 3 tested by the jury); protection against DNS rebinding (TOCTOU) + documented limitations; redirects blocked or revalidated; strict scheme allow-list (`https`/`http`); audit log of blocked calls; bounded and demonstrated timeout and max response size.</td>
</tr>
<tr>
<td>**SEC-THREAT**</td>
<td></td>
<td>SEC</td>
<td>**3**</td>
<td>Threat modeling</td>
<td>Threat model covering workflow execution and outbound calls (named method: assets, entry points, trust boundaries); 1 complete attack chain documented step-by-step (recognized framework) with mitigation (implemented or not) and detection opportunity; chain replayed in a controlled environment with evidence; ≥ 2 detection indicators implemented and triggered on replay.</td>
</tr>
<tr>
<td>**SYS-BACKUP**</td>
<td>Yes (but not mandatory)</td>
<td>SEC/SYS</td>
<td>**2**</td>
<td>Backup and restore</td>
<td>Automated timestamped DB backups stored **outside the DB container**; restoration in **1 single documented command/script**; jury destroys data and observes full restoration live; maximum data loss (RPO) calculated based on frequency; third-party tokens encrypted in backups (or documented protection).</td>
</tr>
<tr>
<td>**SYS-HEALTH**</td>
<td>Yes</td>
<td>SYS</td>
<td>**1**</td>
<td>Health checks</td>
<td>Machine-readable HTTP endpoint detailing each dependency separately (DB, auth providers, worker/hooks); failure of a required dependency → KO status; jury stops the DB container and sees it identified; bounded checks (response **\< 1 s** even if dependency unreachable); no secret, connection string, or stacktrace exposed.</td>
</tr>
<tr>
<td>**SYS-K8S**</td>
<td>Yes</td>
<td>SYS</td>
<td>**3**</td>
<td>Container orchestration</td>
<td>Versioned K8s manifests (deployments, services, ingress/entrypoint, config, secrets); working product on cluster during defense and Web accessible via entrypoint; multi-replica server surviving pod deletion by the jury; config/secrets injected via K8s objects (without requiring `SYS-HEALTH` or `SYS-SECRETS`); CLI diagnosis of a deliberately broken component.</td>
</tr>
<tr>
<td>**SYS-OBS**</td>
<td>Yes</td>
<td>SYS</td>
<td>**3**</td>
<td>Observability</td>
<td>Persisted and **immutable** history of each run (AREA, user, timing, nodes + inputs/outputs, outcome); metrics (run count, failure rate, duration) exposed over HTTP in standard format (e.g., Prometheus); pre-provisioned dashboard starting with the stack without manual setup; Web view showing activity and most failing AREA; history, metrics, and Web views read from the same source of truth.</td>
</tr>
<tr>
<td>**SYS-RELEASE**</td>
<td></td>
<td>SYS</td>
<td>**2**</td>
<td>Release automation</td>
<td>Every merge to `main` builds server & web images **only once**, tags them with commit SHA, and pushes to a registry; a version tag automatically creates a Release (images + Android APK + changelog); deployment using published images (zero build on target) with verifiable version/commit on the app; automatic rollback if post-deployment check fails; redeploy an old release in 1 command; live CI status badge in `README.md`.</td>
</tr>
<tr>
<td>**SYS-SECRETS**</td>
<td>Yes</td>
<td>SYS</td>
<td>**1**</td>
<td>Secrets management</td>
<td>Clean secrets scan across full Git history (or old secrets revoked with proof); complete `.env.example` with descriptions and placeholders; a fresh `git clone` configured via `.env.example` starts the entire product; secrets injected via env/orchestrator (never committed or baked into images); **0 secrets** in logs of a full run (`grep` by the jury).</td>
</tr>
</table>
<database url="https://app.notion.com/p/423e09474cd7816581ccc26a4862942f" inline="false" data-source-url="collection://423e0947-4cd7-818c-a017-000bb70d5d1d">📋 Kanban - Additional Features (D ≥ 8)</database>

---

## 📋 Kanban — Additional Features (D ≥ 8)

| Feature | Status | Priority | Difficulty | Points (D) | Domain | Assigned to | Validation Criteria |
|---|---|---|---|---|---|---|---|
| SYS-RELEASE — Release automation | VALIDATED | P1 - High | 2 - Medium | 2 | SYS | Crabe | Build once on main + tag commit SHA + registry; auto release on tag (images + APK + changelog); auto rollback if check fails; 1-cmd redeploy; README badge. |
| SYS-SECRETS — Secrets management | VALIDATED | P1 - High | 1 - Easy | 1 | SYS | Crabe | Clean secrets scan across full Git history; complete .env.example; fresh git clone starts everything; env/orchestrator injection; 0 secrets in logs (live grep). |
| SYS-K8S — Container orchestration | VALIDATED | P2 - Medium | 3 - Hard | 3 | SYS | Jo and Crabe | Versioned K8s manifests; live cluster accessible via entrypoint; multi-replica surviving pod deletion; K8s config/secrets; live CLI diagnosis. |
| SYS-OBS — Observability | VALIDATED | P2 - Medium | 3 - Hard | 3 | SYS | Crabe | Immutable history (AREA/user/timing/nodes/outcome); HTTP metrics (Prometheus); pre-provisioned dashboard without manual setup; Web view; single source of truth. |
| SYS-BACKUP — Backup and restore | VALIDATED | P2 - Medium | 2 - Medium | 2 | SYS | Gregoire | Timestamped backups outside DB container; 1-command restore; live destructive test before jury; RPO calculated; encrypted tokens in backups. |
| SYS-HEALTH — Health checks | VALIDATED | P1 - High | 1 - Easy | 1 | SYS | Jo | HTTP endpoint detailing DB/auth/hooks separately; KO status if dependency stopped live; < 1 s response even if unreachable; 0 secret/stacktrace exposed. |
| SEC-SSRF — SSRF protection | VALIDATED | P3 - Low | 2 - Medium | 2 | SEC |  | Attack proof before protection; reject private/loopback/reserved IPs (≥3 tested); anti-DNS rebinding; controlled redirects/schemes; block logs; timeout+max size. |
| ENG-TEMPLATES — Shareable templates | VALIDATED | P2 - Medium | 3 - Hard | 3 | ENG | Jo and Crabe | Portable Web export without tokens; import by another user + binding to their services; missing service reported by name; invalid template rejected; versioned format. |
| SEC-GDPR — Personal data compliance | VALIDATED | P3 - Low | 2 - Medium | 2 | SEC |  | Committed data inventory; machine-readable Web export; account deletion erasing data + OAuth2 tokens; log retention enforced; backup policy. |
| SEC-AUTH — Authentication hardening | VALIDATED | P2 - Medium | 2 - Medium | 2 | SEC | Gregoire | Allow-list redirect_uri + anti-replay callback + PKCE (Web AND Mobile); rate-limiting 429 + Retry-After on login/register; IP+time logs without password + 2 indicators. |
| SEC-DEPS — Dependency scanning | REVISIT LATER | P3 - Low | 1 - Easy | 1 | SEC |  | Auto scan server + 2 clients in CI; blocking severity threshold; accessible report + critical flaw explanation; documented exceptions; CVE monitoring. |
| SEC-CRYPTO — Encryption at rest | VALIDATED | P1 - High | 2 - Medium | 2 | SEC | Gregoire | Dump proof before encryption; AEAD encrypted tokens (AES-256-GCM); key outside code/repo/DB; 0 tokens in logs; documented rotation; 1-byte tampering detected. |
| ENG-RETRY — Retries and idempotency | VALIDATED | P3 - Low | 2 - Medium | 2 | ENG |  | Bounded retries + configurable backoff; REAction idempotency explained; inspectable dead-letter store replayable live after outage fix. |
| ENG-EXT — Extensible connectors | VALIDATED | P1 - High | 2 - Medium | 2 | ENG | Crabe | Common validation+execution interface; startup registration; latest node added without touching engine; HOWTOCONTRIBUTE.md followed live; auto /about.json. |
| ENG-ASYNC — Asynchronous execution | VALIDATED | P1 - High | 3 - Hard | 3 | ENG | Jo and Crabe | Execution outside HTTP request; justified broker/queue (Redis); stoppable/restartable worker without job loss; documented 3rd-party timeouts; configurable capacity. |
| ENG-ADMIN — Administration area | VALIDATED | P2 - Medium | 2 - Medium | 2 | ENG | Jawed | Protected admin role; inspect/disable users and services without exposing tokens; audited admin actions (actor + date); link to logs without duplication. |
| ENG-ADR — Architecture decision records | To triage | P3 - Low | 1 - Easy | 1 | ENG |  | ≥ 3 committed ADRs (incl. 1 on workflow engine): context, alternatives rejected for this project, decision, consequences, date/status; defendable by all. |
| AI-EVAL — Model evaluation | VALIDATED | P2 - Medium | 2 - Medium | 2 | AI | Jo | Labeled dataset (≥ 15 ex.) + provenance doc; reproducible metric command; deterministic control; ≥ 2 dated measurements; requires AI-NODE. |
| AI-PROMPT — Prompt versioning | To triage | P1 - High | 1 - Easy | 1 | AI | Jawed | Prompts outside code with version + date; config rollback; 1 command compares 2 versions on ≥ 10 inputs (deterministic mode); ≥ 2 dated comparisons committed. |
| AI-NODE — Autonomous AI node | VALIDATED | P1 - High | 3 - Hard | 3 | AI | Jawed and Jo | AI node integrated into workflows; real/deterministic config switch; bounded costs (quotas/timeouts); cache; dry-run; ≥ 2 use cases; per-instance declared keys. |
| ENG-RETRY | REVISIT LATER | P1 - High | 2 - Medium | 2 | AI | Jo | Persistent suspension (survives restart); edit before approval on Web; rejected distinguished from failed; timeout (1 min in demo); list on Mobile; no model call. |
| AI-GUARD — Prompt injection defense | VALIDATED | P3 - Low | 2 - Medium | 2 | AI |  | Corpus ≥ 20 payloads executed in 1 command; 3rd-party content never treated as instruction; 3 planted PII masked on output and restored; block logs; deterministic mode. |
