# Day 2: OAuth 2.0 / FAPI 1.0 Advanced Security Architecture

## Objectives & Work Completed
- Authored the comprehensive security architecture specification (`docs/architecture/security-architecture.md`).
- Designed the FAPI 1.0 Advanced profile implementation including mTLS client authentication, Holder-of-Key certificate binding (`cnf.x5t#S256`), Pushed Authorization Requests (PAR - RFC 9126), and JARM signed responses.
- Modeled the granular consent data structure with lifecycle states: `AwaitingAuthorisation`, `Authorised`, `Rejected`, `Revoked`, and `Expired`.
- Authored the comprehensive STRIDE threat model covering 10 critical API gateway attack vectors and concrete mitigations (`docs/architecture/threat-model.md`).
- Authored three Mermaid sequence diagrams: AIS Consent Flow, PIS Payment Flow, and Consent Revocation Flow.
