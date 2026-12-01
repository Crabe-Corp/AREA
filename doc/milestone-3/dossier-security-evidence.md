# Security Evidence Dossier (SEC-*)

# 🛡️ Security Evidence Dossier (SEC-\*)
> **Defense Principle**: *Security work must be demonstrated, not just described.* The evaluator may pick any claim in this dossier and request a **live** reproduction. A non-reproducible claim is not validated.
> ⚠️ **Strict prohibition** against including real credentials, tokens, or personal data in the evidence.
---
## 📋 Evidence Entry Template (Duplicate per `SEC-*` feature)
### 🔐 Feature: `SEC-...` — [Feature name]
- **Security claim**: *[Demonstrated security claim]*
- **Owner**: *[Member]*
#### 1. Attack Scenario
- **Attacker & starting point**: *[What they can do, where they start from]*
- **Target / asset at risk**: *[Data, tokens, internal service...]*
- **Action performed**: *[Request, payload, attack loop...]*
- **Expected impact without protection**: *[What would happen if the defense did not exist]*
#### 2. Reproduction
```bash
# Shortest possible command, curl request, script, or test case
# (without undocumented manual configuration)
```
#### 3. Observed Evidence (Before / Without protection)
- *[HTTP response, test result, sanitized log, trace, or screenshot proving the scenario was exercised]*
#### 4. Protection
- *[Exact mechanism that blocks, limits, or detects the attack, and precise location in code/infra]*
#### 5. Verification (Against the protected product)
- *[Re-execution of the attack scenario + observable result distinguishing a blocked attack from an unexecuted scenario]*
#### 6. Limits & Residual Risks
- *[What the protection does NOT cover, assumptions, and known residual risks]*
