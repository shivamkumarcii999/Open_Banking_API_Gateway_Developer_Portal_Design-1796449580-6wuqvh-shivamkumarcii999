# Open Banking API Gateway Architecture Specification

## 1. Executive Summary & Architectural Mandate

Meridian Commercial Bank is deploying a next-generation Open Banking API Gateway to expose core banking services to authorized Third-Party Providers (TPPs) in compliance with international open banking standards (UK OBIE v3.1, PSD2 RTS, ReBIT AA, Australia CDR).

The gateway operates as the hardened, high-availability ingress perimeter standing between external TPP client applications and Meridian's internal core banking infrastructure (Temenos T24 core ledger, payment switches, fraud detection engines, and customer identity stores).

This document details the architectural pattern evaluation, component subsystems, technological selection matrix, and deployment topology required to achieve sub-100ms latency, zero-downtime scalability, and 99.98% operational uptime.

---

## 2. Gateway Architectural Pattern Evaluation

| Architectural Pattern | Structural Description | Advantages | Drawbacks | Architectural Fit for Meridian Bank |
| :--- | :--- | :--- | :--- | :--- |
| **Pattern 1: Centralized Monolithic Gateway** | Single gateway cluster fronting all API domains (accounts, payments, consents, events). | Unified operational dashboard; centralized certificate and mTLS management; single control plane. | Single blast radius (misconfiguration halts all services); uniform scaling cannot accommodate differential load spikes between read-heavy accounts and write-heavy payments. | Rejected for production; used only in early local dev environments. |
| **Pattern 2: Federated Gateway (Gateway per Domain)** | Separate independent gateway clusters dedicated to distinct domains: AIS Gateway, PIS Gateway, Consent Gateway. | Fault isolation; blast radius containment; domain-specific autoscaling (payments cluster scales independently from accounts); granular security controls. | Increased operational overhead; duplicated policy configs; multi-cluster certificate coordination. | **Adopted as Target Architecture**: Segregates payment risk from query traffic. |
| **Pattern 3: BFF (Backend-for-Frontend) Layer** | Specialized client-facing aggregation proxies fronting domain microservices. | Optimized payload shaping per client category (mobile SDK vs server-to-server). | Additional latency hop; violates open banking standardized payload contracts. | Rejected due to regulatory strictness on standard schemas. |
| **Pattern 4: Thin Gateway + Internal Service Mesh** | External gateway terminates public mTLS and enforces FAPI; internal Istio/Linkerd handles microservice mTLS. | Separation of ingress concerns from inter-service orchestration; robust observability. | High infrastructure complexity; operational overhead. | **Adopted for Internal Phase 2 Roadmap**. |

### Decision Rationale
Meridian Bank adopts **Pattern 2: Federated Gateway Architecture** with shared control plane and decoupled data planes. The high-risk Payment Initiation Service (PIS) runs on an isolated data plane with strict dedicated worker pools, ensuring that high-volume AIS balance checks or transaction scraping cannot degrade payment execution.

---

## 3. Subsystem Architecture & Request Pipeline

Every incoming HTTP request traverses an orchestrated sequence of seven specialized gateway subsystems:

```
[ External TPP Client ]
         │ (mTLS / TLS 1.3 Handshake)
         ▼
┌────────────────────────────────────────────────────────┐
│ 1. TLS Termination & eIDAS/OBWAC Certificate Validator │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ 2. FAPI Authentication & Token Introspection Engine    │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ 3. OpenAPI 3.0 Request Schema & Header Validator       │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ 4. Tiered Token Bucket Rate Limiter & Quota Guard      │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ 5. Idempotency Manager (48h Redis Key Deduplication)   │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ 6. Circuit Breaker & Backend Microservice Dispatcher   │
│    (Temenos T24 / Payment Clearing Rails / Consent DB) │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│ 7. Response Transformer & Regulatory Audit Logger      │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
[ Standardized Response Sent to TPP ]
```

### Detailed Subsystem Specifications

#### Subsystem 1: TLS Termination & Certificate Validation
- **Protocol**: Mandates TLS 1.3 with fallback to TLS 1.2 using secure cipher suites (`TLS_AES_256_GCM_SHA384`, `ECDHE-ECDSA-AES256-GCM-SHA384`).
- **Mutual TLS (mTLS)**: Enforces bidirectional certificate exchange. Validates client certificates against trusted regulatory roots (Open Banking UK Directory, eIDAS Qualified Trust Service Providers, ACCC CDR Register).
- **Certificate Revocation Check**: Real-time Online Certificate Status Protocol (OCSP) stapling and CRL cache with 15-minute refresh.

#### Subsystem 2: FAPI Authentication & Token Introspection
- Validates OAuth 2.0 access tokens signed with PS256/ES256.
- **Holder-of-Key Binding**: Extracts the client certificate thumbprint (`x5t#S256`) from the mTLS session and verifies that it strictly matches the `cnf` (confirmation) claim embedded within the JWT access token. Stolen tokens presented without the matching private key are instantly rejected with HTTP 401.
- **Consent Boundary Validation**: Evaluates whether the requested resource and operation fall strictly within the active consent's authorized scope and account ID list.

#### Subsystem 3: OpenAPI 3.0 Schema Validator
- Compiles the published OpenAPI 3.0.3 specification into an in-memory validation tree.
- Verifies required headers: `x-fapi-financial-id`, `x-fapi-interaction-id`, `x-idempotency-key` (on POSTs).
- Validates request body structure against strict JSON schema definitions; rejects unmapped properties to prevent parameter tampering.

#### Subsystem 4: Rate Limiting & Throttling
- Implements a dual Token Bucket and Sliding Window algorithm backed by Redis.
- Enforces tiered quotas:
  - Account Information APIs: 300 requests/minute per TPP.
  - Payment Initiation APIs: 60 requests/minute per TPP.
  - Bulk / Aggregation APIs: 10 requests/minute per TPP.
- Emits RFC-compliant headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `Retry-After`.
- Fully satisfies PSD2 Article 32(3) non-discrimination rules by maintaining identical performance SLAs for bank internal channels.

#### Subsystem 5: Idempotency Manager
- Intercepts state-altering POST requests carrying the mandatory `x-idempotency-key` header.
- Maintains a distributed key cache with a 48-hour Time-to-Live (TTL).
- If a duplicate key is submitted within the window: immediately returns the cached response with `X-Idempotent-Replay: true`, bypassing backend re-execution and preventing double-debits.

#### Subsystem 6: Circuit Breaker & Routing Engine
- Protects the monolithic Temenos T24 core ledger from cascading failure during upstream traffic surges.
- Circuit state machine:
  - **Closed**: Normal operations; requests route to backend.
  - **Open**: Triggered when error rate exceeds 5% or P95 latency exceeds 1,500ms over a 10-second rolling window. Immediately returns `OBEX.System.InternalError` without stressing the core.
  - **Half-Open**: After a 30-second cooldown, routes 5% trial traffic to verify core ledger recovery.

#### Subsystem 7: Response Transformation & Immutable Audit Logger
- Shapes raw internal responses into normalized Open Banking JSON envelopes (`Data`, `Links`, `Meta`).
- Injects correlation tracking: echoes `x-fapi-interaction-id`.
- **Regulatory Audit Log**: Asynchronously publishes structured audit events to an immutable log pipeline (Kafka / OpenSearch) containing: timestamp, client_id, consent_id, endpoint, status_code, latency_ms. PII (account numbers, names, PANs) are cryptographically tokenized or masked.

---

## 4. Technology Selection Matrix

| Evaluation Criteria | Kong Gateway (Enterprise / OSS) | Google Apigee | AWS API Gateway | Tyk Gateway | Custom Go/Python Gateway |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **mTLS / FAPI Support** | Native plugin support; dynamic client cert binding. | Extensive policy engine; native Open Banking accelerators. | Basic mTLS; lacks native FAPI Holder-of-Key binding. | Go-based; native mTLS and OAuth plugins. | Full custom control; high maintenance burden. |
| **Performance (Latency)** | Sub-5ms proxy overhead (OpenResty/Nginx engine). | 15-35ms proxy overhead. | 20-50ms overhead + cold start latency on serverless. | Sub-8ms overhead (Go engine). | Sub-5ms overhead. |
| **Deployment Portability** | Kubernetes, on-premise, AWS, Azure, GCP (DB-less mode). | Multi-cloud via Apigee Hybrid, but proprietary lock-in. | AWS exclusive; zero portability to private cloud. | Containerized anywhere; DB-less or Redis-backed. | Containerized anywhere. |
| **Developer Portal** | Kong Dev Portal (customizable). | Integrated portal, monetization, API analytics. | Minimal built-in portal; requires custom frontend. | Integrated developer portal. | Must build from scratch. |
| **Cost Model** | OSS free tier; predictable enterprise licensing. | Usage-based pricing; escalates sharply beyond 10M calls. | Pay-per-million calls + VPC endpoints. | Predictable per-node licensing. | Internal engineering salary cost ($2.4M budget). |
| **Architectural Verdict** | **Selected Core Gateway Engine** | Rejected (Cost and vendor lock-in risk) | Rejected (Vendor lock-in, lacks FAPI binding) | Viable runner-up | Rejected (High delivery risk for 9-month timeline) |

### Technology Decision: Kong Gateway + Custom Python/FastAPI Extension Layer
Meridian Bank selects **Kong Gateway** in DB-less Declarative Mode as the ingress traffic manager, supplemented by a high-performance **FastAPI Open Banking Gateway Service** for custom consent lifecycle state machines, FAPI token binding, and sandbox execution.

---

## 5. Deployment Topology & High-Availability Architecture

The Open Banking infrastructure is deployed across three Availability Zones (AZ-1, AZ-2, AZ-3) in the sovereign UK/EU Cloud Region (AWS London `eu-west-2`):

```
                        [ Internet Traffic ]
                                 │
                   [ Cloudflare DDoS & WAF Protection ]
                                 │
                   [ Multi-AZ Network Load Balancer ]
                                 │
          ┌──────────────────────┼──────────────────────┐
          │                      │                      │
          ▼                      ▼                      ▼
    [ AZ-1 Ingress ]       [ AZ-2 Ingress ]       [ AZ-3 Ingress ]
    Kong Gateway Pods      Kong Gateway Pods      Kong Gateway Pods
    (Min 4, Max 16 HPA)    (Min 4, Max 16 HPA)    (Min 4, Max 16 HPA)
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │
               [ Internal Service Mesh (mTLS Enforced) ]
                                 │
          ┌──────────────────────┼──────────────────────┐
          ▼                      ▼                      ▼
    [ Consent Service ]    [ Account Service ]    [ Payment Service ]
    (PostgreSQL Cluster)   (Redis Cache Tier)     (ActiveMQ / Kafka)
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │
                    [ Core Banking Integration ]
                    Temenos T24 Core Ledger (Host)
```

### High-Availability Guarantees
- **Horizontal Pod Autoscaling (HPA)**: Gateway pods autoscale based on CPU utilization (>65%) and request queue depth, scaling from 12 pods (normal baseline) to 48 pods during peak traffic events.
- **Multi-AZ Resilience**: Survives the total loss of a single availability zone without customer session disconnection or SLA breach.
- **Disaster Recovery (DR)**: Active-Passive Warm Standby in `eu-west-1` (Dublin) with automated DNS failover (Route 53) within 90 seconds (RTO < 2 minutes, RPO = 0 for payment transactions via synchronous multi-region datastore replication).
