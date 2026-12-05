# Meridian Bank: Open Banking Rate Limiting & Throttling Policy

## 1. Executive Summary & Regulatory Objectives

Rate limiting protects core banking ledgers from exhaustion while ensuring equitable resource distribution among Third-Party Providers (TPPs). Under Open Banking regulations—specifically **PSD2 Article 32(3)**—banks are strictly prohibited from implementing rate limits that constitute "obstacles" to TPP access.

Meridian Commercial Bank balances three critical priorities:
1. **Infrastructure Defense**: Protecting the Temenos T24 core host from traffic spikes.
2. **Equitable Access**: Preventing high-volume aggregators from monopolizing gateway worker capacity.
3. **Regulatory Non-Discrimination**: Enforcing parity between TPP traffic and Meridian's proprietary mobile/web channels.

---

## 2. Algorithm Selection: Token Bucket vs. Sliding Window

| Criteria | Token Bucket Algorithm | Sliding Window Counter | Meridian Architecture Decision |
| :--- | :--- | :--- | :--- |
| **Burst Handling** | Allows controlled bursts up to bucket capacity during quiet periods. | Prevents arbitrary bursts; strictly limits count within sliding window. | **Sliding Window + Token Bucket Hybrid**: Token Bucket allows burstiness for web UI page loads; Sliding Window caps sustained abuse. |
| **Memory Footprint** | Extremely low: stores only last refill timestamp and token count. | Moderate: requires timestamp sorted sets in Redis. | Redis `ZADD` / `ZREMRANGEBYSCORE` clustered key storage. |
| **Predictability** | Predictable average rate; bursts may cause brief backend spikes. | Highly smooth and predictable throughput. | Guarantees backend protection for core ledger. |

---

## 3. Tiered Rate Limiting Hierarchy

Rates are allocated dynamically based on endpoint resource expense:

| Tier Category | Target Endpoints | Rate Limit | Burst Allowance | Justification |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1: Read-Only Query (AIS)** | `/accounts`, `/balances`, `/transactions`, `/beneficiaries` | **300 req / minute** per TPP | Up to 50 requests | Read-heavy queries with Redis caching layer; low core ledger impact. |
| **Tier 2: Payment Initiation (PIS)** | `/domestic-payments`, `/international-payments` | **60 req / minute** per TPP | Up to 10 requests | High-risk state mutation requiring core ledger writes and clearing switch messaging. |
| **Tier 3: Bulk / Aggregation** | `/events` (polling), `/consents` batch queries | **10 req / minute** per TPP | 0 (Strict) | Resource-intensive data sweeps; TPPs are urged to use event webhooks instead. |
| **Tier 4: Public / Sandbox** | `/health`, `/status`, `/portal` | **120 req / minute** per IP | Up to 30 requests | General discovery and monitoring. |

---

## 4. Response Header Standards

Every response emitted by the gateway includes standardized rate limit headers, enabling TPP clients to dynamically pace requests and avoid throttling:

```http
HTTP/1.1 200 OK
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 247
X-RateLimit-Reset: 1700000060
```

When a TPP exhausts its quota, the gateway stops the request at the perimeter and returns an HTTP 429 response:

```http
HTTP/1.1 429 Too Many Requests
Content-Type: application/json
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1700000060
Retry-After: 30

{
  "Code": "OBEX.RateLimit.Exceeded",
  "Id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "Message": "Rate limit quota of 300 requests per 60s exceeded for endpoint category 'accounts'.",
  "Path": "Gateway.RateLimiter",
  "Url": "https://developer.meridianbank.example/errors/OBEX.RateLimit.Exceeded"
}
```

---

## 5. Escalation & Quota Increase Procedure

TPPs with specialized enterprise throughput requirements (e.g., high-volume merchant acquiring aggregators) may request limit increases via the Developer Portal:
1. **Submission**: Submit an API Quota Review request specifying projected requests per second (RPS) and peak traffic profiles.
2. **Review Window**: Automated verification of security posture within 2 business days; manual compliance review by API Platform Lead.
3. **Dedicated Partitioning**: Approved high-volume TPPs receive a dedicated Redis token bucket partition, preventing noisy-neighbor degradation of standard TPPs.
