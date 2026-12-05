# Open Banking Security Architecture: OAuth 2.0 & FAPI 1.0 Advanced

## 1. Executive Summary

Financial APIs handle sensitive customer banking records and real-time monetary transfers, making standard OAuth 2.0 insufficient. Baseline OAuth 2.0 is vulnerable to token interception, authorization code injection, parameter tampering in the browser, and replay attacks.

To address these vulnerabilities, international open banking regimes mandate the **Financial-grade API (FAPI) 1.0 Advanced Security Profile**, established by the OpenID Foundation. FAPI 1.0 Advanced hardens OAuth 2.0 into an ironclad security architecture suitable for high-risk financial infrastructure.

This document establishes the comprehensive security architecture for Meridian Commercial Bank, detailing:
- Mutual TLS (mTLS) and Holder-of-Key sender-constrained tokens
- Authorization Code Flow with PKCE (RFC 7636)
- Pushed Authorization Requests (PAR - RFC 9126)
- JWT-Secured Authorization Response Mode (JARM)
- Token lifecycle governance (issuance, rotation, revocation)
- Multi-regime digital certificate management (eIDAS, OBWAC/OBSEAL, CDR)
- Cryptographic consent data models and state machines

---

## 2. FAPI 1.0 Advanced Security Architecture

The FAPI 1.0 Advanced profile mandates five foundational cryptographic controls beyond standard OAuth 2.0:

```
┌────────────────────────────────────────────────────────────────────────┐
│                   FAPI 1.0 ADVANCED PROFILE PILLARS                     │
├────────────────────────────────────────────────────────────────────────┤
│ 1. Mutual TLS (mTLS)           │ RFC 8705 - Bidirectional X.509 certs │
│ 2. Sender-Constrained Tokens   │ Holder-of-Key binding (x5t#S256 / DPoP)│
│ 3. Pushed Auth Requests (PAR)  │ RFC 9126 - Direct backchannel URI     │
│ 4. JWT Response Mode (JARM)    │ Signed authorization responses         │
│ 5. Proof Key Exchange (PKCE)   │ RFC 7636 - SHA-256 verifier challenge │
└────────────────────────────────────────────────────────────────────────┘
```

### 2.1 Mutual TLS (mTLS) & Sender-Constrained Access Tokens (RFC 8705)
Standard bearer tokens are like cash: anyone who intercepts a bearer token can present it to access customer funds or records. FAPI eliminates this threat via **Mutual TLS Client Authentication and Certificate-Bound Access Tokens**:

1. **TLS Handshake**: During connection establishment to the gateway egress, the TPP must present its X.509 client certificate (issued by an accredited CA).
2. **Thumbprint Calculation**: The gateway computes the SHA-256 cryptographic thumbprint of the client certificate:
   $$\text{x5t\#S256} = \text{Base64URL}(\text{SHA256}(\text{DER}(Cert)))$$
3. **Token Binding**: When the Authorization Server issues an access token, it embeds the certificate thumbprint into the JWT claims under the `cnf` (confirmation) key:
   ```json
   {
     "iss": "https://auth.meridianbank.example",
     "sub": "cust-8921-prod-01",
     "aud": "https://api.meridianbank.example",
     "client_id": "tpp-fintech-demo-01",
     "consent_id": "8e45fa67-b892-4f0e-9201-9871ab34cd01",
     "scope": "accounts payments",
     "exp": 1700003600,
     "cnf": {
       "x5t#S256": "b64url_hash_of_tpp_client_certificate"
     }
   }
   ```
4. **Gateway Enforcement**: On every subsequent API request, the gateway extracts the presenting client certificate from the active mTLS session, recomputes the SHA-256 thumbprint, and compares it with the `cnf.x5t#S256` claim inside the token. If they do not match, the request is immediately rejected with HTTP 401 Unauthorized. A stolen token is completely useless without the attacker possessing the corresponding private key!

---

### 2.2 Pushed Authorization Requests (PAR - RFC 9126)
In conventional OAuth 2.0, the authorization parameters (`client_id`, `scope`, `redirect_uri`, `claims`) are passed as URL query parameters in the customer's browser redirect. This exposes sensitive request parameters to:
- Browser history inspection
- HTTP `Referer` header leakage to third-party CDNs
- Web proxy and gateway access logs
- URL truncation and injection attacks

**PAR solves this by shifting the request to an authenticated backchannel**:
1. The TPP makes an authenticated HTTP `POST /oauth/par` call directly to the bank's Authorization Server via mTLS, transmitting the full authorization payload.
2. The Authorization Server validates the parameters and stores them securely in memory with a short expiration (90 seconds).
3. The server responds with an opaque URI reference:
   ```json
   {
     "request_uri": "urn:ietf:params:oauth:request_uri:8e45fa67-b892-4f0e-9201-9871ab34cd01",
     "expires_in": 90
   }
   ```
4. The TPP redirects the customer's browser to `GET /oauth/authorize?client_id=...&request_uri=urn:...`. The customer's browser URL contains zero sensitive data.

---

### 2.3 Proof Key for Code Exchange (PKCE - RFC 7636)
PKCE protects against authorization code interception attacks, especially in mobile apps and web redirects:
1. **High-Entropy Verifier**: The TPP generates a cryptographically random string (`code_verifier`) between 43 and 128 characters using unreserved URL-safe characters:
   $$\text{code\_verifier} \in [A\text{-}Z, a\text{-}z, 0\text{-}9, \text{-}, \text{.}, \text{\_}, \sim]$$
2. **Challenge Computation**: The TPP computes the S256 code challenge:
   $$\text{code\_challenge} = \text{Base64URL}(\text{SHA256}(\text{code\_verifier}))$$
3. **Authorization Phase**: The `code_challenge` and `code_challenge_method=S256` are submitted in the PAR request. The bank records the challenge.
4. **Token Phase**: When exchanging the issued authorization code at `POST /oauth/token`, the TPP must supply the raw `code_verifier`. The Authorization Server computes `SHA256(code_verifier)` and verifies equality with the stored challenge. If an attacker intercepts the authorization code in the browser redirect, they cannot exchange it for a token because they do not have the client's private `code_verifier`.

---

### 2.4 JWT-Secured Authorization Response Mode (JARM)
Traditional OAuth 2.0 returns the authorization code and state as plain query parameters in the redirect URL (`https://tpp.example/cb?code=abc&state=xyz`). This enables response parameter tampering, code injection, and state manipulation.

**JARM mitigates this by encrypting and signing the authorization response**:
- The Authorization Server wraps the code, state, and expiration into a JSON payload and signs it using its private RSA/EC key (`PS256` or `ES256`).
- The signed response is passed as a JWT parameter: `https://tpp.example/cb?response=eyJhbGciOi...`
- The TPP verifies the signature using the bank's public JWKS (`/oauth/jwks.json`), ensuring cryptographic proof of origin and integrity.

---

## 3. End-to-End Cryptographic Sequence Workflows

### 3.1 Account Information Service (AIS) End-to-End Consent Journey

```mermaid
sequenceDiagram
    autonumber
    participant Customer as Bank Customer
    participant TPP as TPP Application
    participant Gateway as Meridian API Gateway
    participant AuthServer as Meridian Auth Server
    participant ConsentSvc as Consent Microservice
    participant CoreAPI as Account Microservice

    Note over TPP,Gateway: Phase 1: Backchannel Consent Creation
    TPP->>Gateway: POST /v3.1/consents (Permissions, Expiry, FAPI Headers)
    Gateway->>ConsentSvc: Persist Consent (Status: AwaitingAuthorisation)
    ConsentSvc-->>Gateway: Created (ConsentId)
    Gateway-->>TPP: 201 Created (ConsentId, Status=AwaitingAuthorisation)

    Note over TPP,AuthServer: Phase 2: Pushed Authorization Request (PAR)
    TPP->>AuthServer: POST /oauth/par (mTLS, client_id, consent_id, code_challenge, state)
    AuthServer-->>TPP: 201 Created (request_uri, expires_in=90s)

    Note over Customer,AuthServer: Phase 3: Customer SCA & Consent Journey
    TPP->>Customer: 302 Redirect to /oauth/authorize?request_uri=...
    Customer->>AuthServer: Load Consent Screen
    AuthServer->>Customer: Present Strong Customer Authentication (Biometric / Password + OTP)
    Customer->>AuthServer: Authorize Consent (Select Account IDs)
    AuthServer->>ConsentSvc: Transition Status to 'Authorised'
    AuthServer-->>TPP: 302 Redirect (JARM Signed JWT Response: code, state)

    Note over TPP,AuthServer: Phase 4: Token Exchange with PKCE
    TPP->>AuthServer: POST /oauth/token (code, code_verifier, client_cert via mTLS)
    AuthServer->>AuthServer: Verify SHA256(code_verifier) == code_challenge
    AuthServer->>AuthServer: Bind Client Cert Thumbprint to Token (cnf claim)
    AuthServer-->>TPP: 200 OK (access_token [HoK], refresh_token, id_token)

    Note over TPP,CoreAPI: Phase 5: Resource Access
    TPP->>Gateway: GET /v3.1/accounts (Bearer HoK Token, mTLS Handshake)
    Gateway->>Gateway: Validate Token Signature & Match Cert Thumbprint
    Gateway->>Gateway: Enforce Consent Boundary & Token Bucket Rate Limit
    Gateway->>CoreAPI: Fetch Consented Accounts
    CoreAPI-->>Gateway: Raw Account Entities
    Gateway-->>TPP: 200 OK (Standardized Open Banking Envelope)
```

---

### 3.2 Payment Initiation Service (PIS) Payment Execution Journey

```mermaid
sequenceDiagram
    autonumber
    participant Customer as Payer (Customer)
    participant TPP as PISP Application
    participant Gateway as Meridian API Gateway
    participant AuthServer as Meridian Auth Server
    participant PaymentSvc as Payment Clearing Engine

    Note over TPP,Gateway: Step 1: Payment Consent Establishment
    TPP->>Gateway: POST /v3.1/domestic-payment-consents (Amount, Creditor, Risk)
    Gateway-->>TPP: 201 Created (ConsentId, Status=AwaitingAuthorisation)

    Note over TPP,AuthServer: Step 2: Dedicated Payment Authorization
    TPP->>AuthServer: POST /oauth/par (consent_id, scope=payments)
    AuthServer-->>TPP: request_uri
    TPP->>Customer: Redirect for SCA Approval
    Customer->>AuthServer: Authorize Payment Order (£450.00 to Creditor)
    AuthServer-->>TPP: Redirect with Auth Code

    Note over TPP,AuthServer: Step 3: Payment Token Exchange
    TPP->>AuthServer: POST /oauth/token (code, code_verifier)
    AuthServer-->>TPP: access_token (Scoped for single payment execution)

    Note over TPP,PaymentSvc: Step 4: Idempotent Payment Submission
    TPP->>Gateway: POST /v3.1/domestic-payments (x-idempotency-key, ConsentId)
    Gateway->>Gateway: Check Redis Idempotency Cache (Deduplication Guard)
    Gateway->>PaymentSvc: Dispatch to UK Faster Payments Rail
    PaymentSvc-->>Gateway: Settlement In Process / Accepted
    Gateway-->>TPP: 201 Created (DomesticPaymentId, Status=AcceptedSettlementCompleted)

    Note over TPP,Gateway: Step 5: Real-Time Status Inquiries
    TPP->>Gateway: GET /v3.1/domestic-payments/{id}
    Gateway-->>TPP: 200 OK (Payment Lifecycle Status)
```

---

### 3.3 Customer-Initiated Consent Revocation & Event Notification

```mermaid
sequenceDiagram
    autonumber
    participant Customer as Bank Customer
    participant MobileApp as Meridian Mobile Banking App
    participant ConsentSvc as Consent Microservice
    participant Gateway as API Gateway
    participant EventQueue as Security Event Pipeline (SSE)
    participant TPP as Third-Party Provider

    Customer->>MobileApp: Navigate to "Connected Open Banking Apps"
    MobileApp->>ConsentSvc: DELETE /consents/{consentId}
    ConsentSvc->>ConsentSvc: Transition Status to 'Revoked'
    ConsentSvc->>Gateway: Invalidate Active Access & Refresh Tokens
    ConsentSvc->>EventQueue: Publish 'urn:bank:events:consent-revoked'

    alt Webhook Push Mode
        EventQueue->>TPP: POST /webhooks (Security Event Token SET signed with PS256)
        TPP-->>EventQueue: 202 Accepted
    else Polling Mode
        TPP->>Gateway: POST /v3.1/events (Poll with ack=[...])
        Gateway-->>TPP: 200 OK (Aggregated SET tokens)
    end
```

---

## 4. Multi-Regime Digital Certificate Governance

Open Banking depends on Public Key Infrastructure (PKI) to establish dynamic mutual trust without manual pre-shared credentials. Meridian Bank supports three regulatory certificate regimes:

| Regime | Transport Certificate (mTLS) | Signing Certificate (JWS/JARM) | Certificate Authority / Trust Anchor | Revocation Check Protocol |
| :--- | :--- | :--- | :--- | :--- |
| **UK Open Banking** | **OBWAC** (Open Banking Web Access Certificate) | **OBSEAL** (Open Banking Electronic Seal) | Open Banking Directory Root CA | Directory API + OCSP Real-Time Verification |
| **EU PSD2** | **eIDAS QWAC** (Qualified Web Authentication Certificate) | **eIDAS QSEAL** (Qualified Electronic Seal) | Qualified Trust Service Providers (QTSPs) on EU Trusted Lists (LOTL) | OCSP stapling with 15-min cache + CRL fallback |
| **Australia CDR** | **CDR Client TLS Certificate** | **CDR Signed JWT Key** | ACCC Register CA | Real-time validation against CDR Participant Registry |

---

## 5. Threat Model: STRIDE Framework Analysis

The API Gateway is evaluated against the STRIDE threat categorization model:

| STRIDE Threat | Attack Vector / Scenario | Likelihood | Impact | Architectural Mitigation Strategy |
| :--- | :--- | :--- | :--- | :--- |
| **Spoofing** | Adversary presents a forged client identity or copied Bearer token. | High | Critical | **FAPI mTLS + Holder-of-Key Binding**: Enforce `cnf.x5t#S256` matching; token cannot be used without the private key. |
| **Tampering** | Parameter manipulation in browser redirect (modifying amount or account ID). | High | Critical | **PAR (RFC 9126) & JARM**: Backchannel request storage renders browser redirects tamper-proof; responses signed with PS256. |
| **Repudiation** | TPP claims they never initiated a fraudulent domestic payment order. | Medium | High | **Cryptographic Audit Log**: Store raw JWS request signatures, `x-idempotency-key`, and mTLS thumbprints in an immutable Merkle audit log. |
| **Information Disclosure** | Leakage of account balances or PAN numbers in gateway debug logs. | High | Critical | **PII Tokenization Filter**: Response transformer sanitizes payloads before logging; strict field-level masking of sensitive records. |
| **Denial of Service** | Rogue TPP floods `/accounts/transactions` with 50,000 req/hr. | High | High | **Tiered Token Bucket Rate Limiting**: Enforce 300 req/min for accounts, 60 req/min for payments with automatic HTTP 429 throttling. |
| **Elevation of Privilege** | TPP with consent for `ReadAccountsBasic` queries `/balances` endpoint. | Medium | High | **Strict Consent Scope Engine**: Gateway dynamically inspects active consent permission array prior to dispatching request to core banking. |
