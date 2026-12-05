# Meridian Bank: API Monitoring, Observability & Incident Response Specification

## 1. The Three Pillars of Open Banking Observability

Regulatory compliance under UK OBIE and PSD2 requires comprehensive visibility into gateway performance, security events, and transaction latencies:

```
┌────────────────────────────────────────────────────────────────────────┐
│                     THREE PILLARS OF OBSERVABILITY                     │
├────────────────────────────────────────────────────────────────────────┤
│ 1. Metrics  │ Prometheus time-series (RPS, P50/P95/P99 latency, 5xx)  │
│ 2. Logs     │ OpenSearch structured JSON logs with PII sanitization    │
│ 3. Traces   │ OpenTelemetry / Jaeger distributed trace propagation     │
└────────────────────────────────────────────────────────────────────────┘
```

### 1.1 Metrics Instrumentation (Prometheus / Grafana)
The gateway exposes standard Prometheus metrics at `/metrics`:
- `openbanking_requests_total{tpp_id, endpoint, method, status}`: Total request counter.
- `openbanking_request_duration_seconds_bucket{endpoint}`: Latency histogram for P50, P95, and P99 calculation.
- `openbanking_active_consents_count{status}`: Live count of authorized vs revoked consents.
- `openbanking_rate_limit_throttled_total{tpp_id}`: Throttled request counter.

### 1.2 Structured Audit Logging
Every API transaction is logged with sufficient detail for regulatory audits while strictly prohibiting sensitive data leakage:
- **Mandatory Log Attributes**: `timestamp` (ISO 8601), `x-fapi-interaction-id`, `client_id`, `endpoint`, `http_method`, `status_code`, `latency_ms`, `consent_id`.
- **Strict Masking Rules**: Account numbers, debtor/creditor names, PANs, and balance amounts are replaced with cryptographically salted hashes or token placeholders (`******1203`).

### 1.3 Distributed Tracing (OpenTelemetry)
Traces follow incoming requests through each hop:
$$\text{mTLS Ingress} \rightarrow \text{FAPI Token Validation} \rightarrow \text{Schema Validation} \rightarrow \text{Rate Limiter} \rightarrow \text{Core Temenos Host} \rightarrow \text{Audit Pipeline}$$
Identifies microservice bottlenecks before they violate regulatory latency limits.

---

## 2. Regulatory SLA Thresholds & Obligations

UK Open Banking and PSD2 mandate strict operational thresholds:

| Metric | Regulatory Threshold | Measurement Window | Meridian Target SLA |
| :--- | :--- | :--- | :--- |
| **Gateway Availability** | **&gt;= 99.5%** | Calendar quarter (excluding planned downtime) | **99.985%** |
| **Response Latency (P95)** | **&lt;= 1.5 seconds** | Measured at gateway egress | **&lt; 85 ms** |
| **5xx Server Error Rate** | **&lt;= 0.5%** | Percentage of total incoming requests | **&lt; 0.05%** |
| **Planned Maintenance** | **&lt;= 4 hours / quarter** | Must notify TPPs 48 hours in advance | **&lt; 1 hour / quarter** |

---

## 3. Alerting Hierarchy & Escalation Runbook

| Severity | Threshold Condition | Target Response Time | Notification Channels | Runbook Action |
| :--- | :--- | :--- | :--- | :--- |
| **P1 - Critical** | Gateway availability &lt; 99% OR 5xx error rate &gt; 2% for 3 mins | **&lt; 15 minutes** | PagerDuty call + SMS to SRE Lead and Chief Compliance Officer | Failover to Dublin DR cluster; notify regulator within 4 hours. |
| **P2 - High** | P95 egress latency &gt; 1,500ms for 5 mins | **&lt; 30 minutes** | PagerDuty + Slack `#war-room` | Scale out gateway worker pods; trip circuit breaker on slow core adapters. |
| **P3 - Medium** | Single endpoint returning 500 errors (e.g. `/standing-orders`) | **&lt; 2 hours** | Slack `#openbanking-alerts` + Email | Restart faulty service pod; rollback recent microservice deployment. |
| **P4 - Low** | Single TPP exceeding rate limits repeatedly | **&lt; 24 hours** | Developer Support Jira Ticket | Reach out to TPP developer to configure client-side backoff. |

---

## 4. Regulatory Incident Notification & Blameless Post-Incident Review (PIR)

- **Regulator Escalation (within 4 hours)**: In the event of an unscheduled outage exceeding 30 minutes, a formal Major Incident Notification is submitted to the Financial Conduct Authority (FCA) / European Banking Authority (EBA) detailing impact, root cause, and remediation steps.
- **Blameless PIR (within 5 business days)**: Engineering produces a comprehensive Post-Incident Review document utilizing the 5 Whys framework, detailing timeline, affected TPPs, and preventative architectural enhancements.
