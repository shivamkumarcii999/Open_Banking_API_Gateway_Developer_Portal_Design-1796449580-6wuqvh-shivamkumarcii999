# Meridian Bank: Open Banking Sandbox Specification

## 1. Regulatory Context (PSD2 Article 30(5))

European Union PSD2 Article 30(5) and UK Open Banking operational guidelines mandate that banks provide an operational testing facility (sandbox) to authorized third parties at least three months prior to production go-live.

A static mock server that simply returns static JSON files does not meet regulatory compliance. The sandbox must be **dynamic, stateful, and mirror production API contracts, security profiles, and error semantics**.

---

## 2. Dynamic Sandbox Architecture

```
┌────────────────────────────────────────────────────────┐
│               MERIDIAN DYNAMIC SANDBOX ARCHITECTURE     │
├────────────────────────────────────────────────────────┤
│ 1. Synthetic Data Engine  │ Edge-case multi-currency   │
│ 2. Interactive Consent UI │ Mock Bank login & SCA      │
│ 3. Simulated Payment Rails│ Full lifecycle settlement  │
│ 4. Error Injection Engine │ Header & path triggers     │
│ 5. State Reset Endpoint   │ Instant pristine database  │
└────────────────────────────────────────────────────────┘
```

### 2.1 Synthetic Data Engine
- **Multi-Currency Coverage**: British Pounds (GBP), Euros (EUR), and US Dollars (USD).
- **Diverse Account Types**: Personal Checking (`CurrentAccount`), Savings (`Savings`), Business Operating Accounts (`CurrentAccount`), and Credit Cards (`CreditCard`).
- **Realistic Transaction Profiles**: Over 50 realistic historical transactions spanning utilities, grocery stores, corporate payroll, subscriptions, and cross-border transfers. Includes real Merchant Category Codes (MCCs: 5411, 5814, 5735, 6012, 7372).

### 2.2 Simulated Consent Journey
- Provides an interactive customer authorization screen (`/oauth/authorize`).
- Simulates Strong Customer Authentication (SCA) with instant approval or rejection paths.
- Enforces consent permissions strictly against subsequent resource requests.

### 2.3 Simulated Payment Rails
- Simulates realistic payment settlement state progression:
  $$\text{AwaitingAuthorisation} \longrightarrow \text{AcceptedSettlementInProcess} \longrightarrow \text{AcceptedSettlementCompleted}$$
- Generates corresponding real-time event notifications (`urn:bank:events:payment-status-changed`) for testing webhook ingestion.

### 2.4 Error Injection Mechanism
Enables TPPs to test client-side resilience and error handling:
1. **Header Trigger**: Pass `x-simulate-error: 401 | 403 | 429 | 500` on any request to trigger immediate standardized RFC 7807 problem responses.
2. **Account Identifier Trigger**: Querying an account ID prefixed with `ERR_` (e.g. `/accounts/ERR_CORE_TIMEOUT`) triggers a simulated core banking timeout (HTTP 500).

### 2.5 Data Reset Endpoint
Developers can reset their sandbox environment to initial pristine baseline at any time:
```http
POST /v3.1/sandbox/reset HTTP/1.1
Host: sandbox.api.meridianbank.example
```
Resets all accounts, balances, transactions, and clears rate limit counters.
