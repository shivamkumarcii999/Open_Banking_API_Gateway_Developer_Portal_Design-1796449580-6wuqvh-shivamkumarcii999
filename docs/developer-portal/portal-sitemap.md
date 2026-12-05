# Meridian Bank Developer Portal: Information Architecture & Sitemap

## 1. Information Architecture Principles

The Meridian Bank Developer Portal is designed with an API-as-a-Product philosophy, benchmarked against developer experience leaders (Stripe, Twilio, Plaid). The portal optimizes for **Time to First API Call (TTFAC)**, targeting sub-15 minute onboarding and sub-30 minute first successful authenticated transaction.

### User Personas Supported
1. **Persona A: Solo FinTech Developer**
   - Goal: Quickly test integration feasibility, read copyable code snippets, test sandbox consent flows without sales interaction.
   - Entry Point: Getting Started Guide & Interactive API Explorer.
2. **Persona B: Enterprise Bank Integration Team**
   - Goal: Evaluate compliance conformance (FAPI 1.0 Advanced, mTLS certs), download formal OpenAPI 3.0 specs, check SLA uptime guarantees.
   - Entry Point: Architecture Specifications & Security Guides.
3. **Persona C: Compliance & Legal Officer**
   - Goal: Review regulatory accreditation (UK OBIE, PSD2 RTS, CDR), data privacy safeguards, consent retention, and dispute resolution.
   - Entry Point: Regulatory Matrix & Governance Policies.

---

## 2. Portal Sitemap & Navigation Structure

```
Meridian Open Banking Developer Portal
├── 1.0 Home & Overview
│   ├── 1.1 Value Proposition & Supported Standards (OBIE, PSD2, AA, CDR)
│   ├── 1.2 Live Sandbox SLA Status Banner (99.98% Uptime, P95 <42ms)
│   └── 1.3 Quick Action Tiles (Quickstart, Explorer, OAuth Tester)
│
├── 2.0 Getting Started Guide
│   ├── 2.1 4-Step Quickstart (Registration -> Consent -> Token -> Call)
│   ├── 2.2 Multi-Language SDK Snippets (Python, Node.js, Java, cURL)
│   └── 2.3 Postman Collection & Pre-built Environment Download
│
├── 3.0 Interactive API Explorer (Try-It Console)
│   ├── 3.1 Consent Management (/consents, /consents/{id})
│   ├── 3.2 Accounts & Balances (/accounts, /balances, /transactions, /beneficiaries)
│   ├── 3.3 Payment Initiation (/domestic-payments, /international-payments)
│   └── 3.4 Event Notifications (/event-subscriptions, /events)
│
├── 4.0 Authentication & FAPI Security Guide
│   ├── 4.1 OAuth 2.0 Authorization Code Flow with PKCE (RFC 7636)
│   ├── 4.2 FAPI 1.0 Advanced Profile (mTLS & Holder-of-Key Binding)
│   ├── 4.3 Pushed Authorization Requests (PAR - RFC 9126)
│   └── 4.4 Cryptographic Certificate Management (eIDAS / OBWAC / CDR)
│
├── 5.0 Interactive Consent Journey Simulator
│   ├── 5.1 Step 1: PAR Registration
│   ├── 5.2 Step 2: Customer Consent Screen & Account Selection
│   ├── 5.3 Step 3: Authorization Code Delivery
│   └── 5.4 Step 4: Token Exchange & Claims Inspector
│
├── 6.0 Developer Dashboard (TPP Self-Service Console)
│   ├── 6.1 Application Management (App Name, Client ID, Client Secret)
│   ├── 6.2 mTLS Transport & Signing Certificate Upload
│   ├── 6.3 Redirect URI Management & Webhook Subscriptions
│   └── 6.4 Real-Time Quota Consumption & Latency Analytics
│
├── 7.0 API Governance & Error Taxonomy
│   ├── 7.1 Standard RFC 7807 Error Code Matrix
│   ├── 7.2 Root Cause & Resolution Diagnostics
│   ├── 7.3 Rate Limiting Tier Policies & Response Headers
│   └── 7.4 API Versioning & Sunset Lifecycle (/v3.1)
│
├── 8.0 Live Status & Reliability Dashboard
│   ├── 8.1 Real-Time Uptime Percentiles (99.985%)
│   ├── 8.2 Gateway Egress Latency Gauges (P50, P95, P99)
│   ├── 8.3 Error Rate Percentages (<0.02%)
│   └── 8.4 Scheduled Maintenance Windows & Status History
│
└── 9.0 "Open Gateway: The API Platform Challenge"
    ├── 9.1 Role-Playing Game Mode (Priya Mehta, API Platform Lead)
    ├── 9.2 Three Strategic Dilemmas (Lock-in, Security, Hostile TPP)
    └── 9.3 Real-time Multi-Dimensional Rubric Score & Badge Engine
```
