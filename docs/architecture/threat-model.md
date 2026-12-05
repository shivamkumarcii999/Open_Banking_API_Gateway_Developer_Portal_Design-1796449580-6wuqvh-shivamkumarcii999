# Open Banking API Gateway: Comprehensive Threat Model (STRIDE Framework)

## 1. Overview & Threat Assessment Framework

Meridian Commercial Bank's Open Banking API Gateway handles public ingress traffic from hundreds of external third-party fintech applications. Because these interfaces access customer balances and directly trigger real-time monetary movements, they represent high-value targets for cyber adversaries.

This threat model employs Microsoft's **STRIDE** methodology (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege) along with **OWASP API Security Top 10 (2023)** to systematically analyze, classify, and mitigate vulnerabilities across the Open Banking surface area.

---

## 2. Top 10 Security Threats & Technical Mitigations

### Threat 1: Bearer Token Interception & Replay Attacks
- **STRIDE Category**: Spoofing / Elevation of Privilege
- **OWASP Reference**: API2:2023 Broken Authentication
- **Attack Vector**: An attacker sniffing network traffic at insecure Wi-Fi access points or compromising a third-party server intercepts an unconstrained OAuth 2.0 Bearer token and replays it to exfiltrate customer account balances or initiate transfers.
- **Likelihood**: High | **Impact**: Critical
- **Technical Mitigation**:
  1. **FAPI 1.0 Advanced Holder-of-Key Binding (RFC 8705)**: All access tokens issued by Meridian Bank are cryptographically bound to the TPP's X.509 client certificate via the `cnf.x5t#S256` claim.
  2. **Gateway Egress Verification**: The API Gateway extracts the client certificate presented during the TLS handshake, computes its SHA-256 hash, and compares it to the token's `cnf` claim. If an intercepted token is presented by an attacker without the matching private key, the request is instantly rejected (HTTP 401).
  3. **Short Token Lifespans**: Access tokens have an enforced lifespan of 3,600 seconds (1 hour).

---

### Threat 2: Authorization Parameter Tampering in Browser Redirects
- **STRIDE Category**: Tampering
- **OWASP Reference**: API5:2023 Broken Function Level Authorization
- **Attack Vector**: A malicious browser extension or malware on the customer's device intercepts the initial OAuth redirect and modifies the `amount`, `creditor_account`, or `scope` parameters before submitting to the bank.
- **Likelihood**: Medium | **Impact**: Critical
- **Technical Mitigation**:
  1. **Pushed Authorization Requests (PAR - RFC 9126)**: Meridian rejects direct parameter transmission in frontchannel URLs. The TPP must push parameters via authenticated backchannel `POST /oauth/par` and receives a single-use, 90-second `request_uri`.
  2. **JWT Secured Authorization Response Mode (JARM)**: Authorization responses (code, state) are signed by the bank using PS256, preventing client-side response alteration.

---

### Threat 3: Consent Scope Escalation & Cross-Account Boundary Violations
- **STRIDE Category**: Elevation of Privilege
- **OWASP Reference**: API1:2023 Broken Object Level Authorization (BOLA)
- **Attack Vector**: A TPP granted access only to `ReadAccountsBasic` attempts to access detailed transaction statements, or attempts to query `AccountId` belonging to a customer who never consented.
- **Likelihood**: High | **Impact**: Critical
- **Technical Mitigation**:
  1. **Granular Consent Policy Engine**: The gateway intercepts every request, inspects the associated `consent_id`, and verifies that:
     - The requested endpoint verb/path matches granted permissions (e.g. `/transactions` requires `ReadTransactionsDetail`).
     - The requested `{accountId}` path parameter is explicitly enumerated in `AuthorisedAccounts`.
  2. Any discrepancy generates an immediate HTTP 403 Forbidden with standardized error code `OBEX.Consent.Invalid`.

---

### Threat 4: Distributed Denial of Service (DDoS) & Rate Limit Exhaustion
- **STRIDE Category**: Denial of Service
- **OWASP Reference**: API4:2023 Unrestricted Resource Consumption
- **Attack Vector**: A compromised TPP or distributed botnet floods the API Gateway with 50,000 requests per minute, exhausting gateway worker threads and degrading core banking services for retail users.
- **Likelihood**: High | **Impact**: High
- **Technical Mitigation**:
  1. **Multi-Layer Throttling**:
     - Edge layer: Cloudflare WAF and DDoS mitigation with IP reputation filtering.
     - Gateway layer: Redis-backed Token Bucket and Sliding Window rate limiting per TPP `client_id` and IP.
  2. **Tiered Allocations**: Accounts (300 req/min), Payments (60 req/min), Bulk (10 req/min).
  3. **Early Rejection**: Throttled requests are stopped at the gateway perimeter with HTTP 429 and `Retry-After` header, shielding internal microservices from load.

---

### Threat 5: Idempotency Key Collision & Double Payment Execution
- **STRIDE Category**: Tampering / Repudiation
- **OWASP Reference**: API6:2023 Unrestricted Access to Sensitive Business Flows
- **Attack Vector**: Network timeout occurs between TPP and Gateway during payment initiation. The TPP retries the payment, causing two identical debit transactions from the customer's account.
- **Likelihood**: High | **Impact**: Critical
- **Technical Mitigation**:
  1. **Mandatory Idempotency Keys**: All `POST /domestic-payments` requests require `x-idempotency-key` (UUID v4).
  2. **Distributed Redis Cache**: The gateway records the key with an atomic `SETNX` lock and 48-hour TTL.
  3. **Duplicate Detection**: If a request arrives with an existing key, the gateway returns the cached response with `X-Idempotent-Replay: true` without dispatching to payment rails.

---

### Threat 6: Sensitive Financial Data Leakage in Logs & Diagnostics
- **STRIDE Category**: Information Disclosure
- **OWASP Reference**: API3:2023 Broken Object Property Level Authorization
- **Attack Vector**: Plain-text customer account numbers, transaction descriptions, or credit card PANs are written to gateway application logs or Splunk indexers, violating GDPR and PCI-DSS.
- **Likelihood**: High | **Impact**: Critical
- **Technical Mitigation**:
  1. **PII Sanitization Filter**: The gateway log formatter intercepts and scrubs all response bodies.
  2. **Mandatory Masking**: Account numbers are masked as `******1203`, card PANs as `4532XXXXXXXX8819`.
  3. **Opaque External Identifiers**: Internal database sequential IDs are never exposed; only cryptographically generated UUIDs are shared with TPPs.

---

### Threat 7: Client Certificate Spoofing & Invalid QWAC Certificates
- **STRIDE Category**: Spoofing
- **OWASP Reference**: API2:2023 Broken Authentication
- **Attack Vector**: An adversary generates a self-signed X.509 certificate presenting a legitimate TPP's company name to gain unauthorized API access.
- **Likelihood**: Medium | **Impact**: Critical
- **Technical Mitigation**:
  1. **Strict Root of Trust Validation**: Gateway TLS termination validates certificates against official regulatory trust stores (Open Banking Directory CA, EU Qualified Trust Service Providers, ACCC CDR Registry).
  2. **Real-Time Revocation Checking**: Gateway performs Online Certificate Status Protocol (OCSP) verification with OCSP stapling and CRL checks every 15 minutes.

---

### Threat 8: Cross-Site Request Forgery (CSRF) in Authorization Flow
- **STRIDE Category**: Tampering / Elevation of Privilege
- **OWASP Reference**: API2:2023 Broken Authentication
- **Attack Vector**: An attacker lures a user to a malicious site that triggers an unauthorized bank authorization redirect, linking the attacker's TPP account to the victim's bank account.
- **Likelihood**: Medium | **Impact**: High
- **Technical Mitigation**:
  1. **Cryptographic State Parameter**: The authorization initiation mandates a cryptographically secure random `state` parameter generated by the TPP.
  2. **Strict Verification**: The TPP verifies the exact match of the returned `state` parameter before initiating token exchange.
  3. **PKCE Enforcement**: Without the victim client's `code_verifier`, the authorization code cannot be traded for tokens.

---

### Threat 9: Backend Core Banking System Exhaustion (Cascading Failure)
- **STRIDE Category**: Denial of Service
- **OWASP Reference**: API8:2023 Security Misconfiguration
- **Attack Vector**: High volume of legitimate open banking queries overwhelms the legacy Temenos T24 core banking host, causing complete disruption of branches, ATMs, and mobile banking.
- **Likelihood**: Medium | **Impact**: Critical
- **Technical Mitigation**:
  1. **Circuit Breaker Pattern**: Gateway monitors backend latency and 5xx error rates. If errors exceed 5% or latency exceeds 1.5s over a 10s sliding window, the circuit trips to Open state.
  2. **Graceful Degradation**: Requests fail fast with HTTP 500 `OBEX.System.InternalError`, preventing queue pileup on the core ledger.
  3. **Caching Layer**: Account details and non-volatile metadata are cached in Redis with short TTLs (60s), absorbing 80% of read traffic.

---

### Threat 10: Insider Threat & Unauthorized Administrative Overrides
- **STRIDE Category**: Elevation of Privilege
- **OWASP Reference**: API10:2023 Unsafe Consumption of APIs
- **Attack Vector**: A rogue bank employee or compromised operator credentials are used to manually modify TPP permissions, approve unvetted fintechs, or disable rate limits.
- **Likelihood**: Low | **Impact**: Critical
- **Technical Mitigation**:
  1. **Dual-Control (Four-Eyes Principle)**: Administrative actions (TPP whitelist modification, tier adjustments) require independent approval from both API Platform Lead and Chief Compliance Officer.
  2. **Immutable Audit Ledger**: All configuration modifications and secret rotations are logged to an append-only, tamper-evident Merkle tree audit log with WORM (Write Once, Read Many) cloud storage.
