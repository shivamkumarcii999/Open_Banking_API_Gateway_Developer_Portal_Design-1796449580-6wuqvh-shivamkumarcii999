# Meridian Commercial Bank: Open Banking Deployment Topology & High-Availability Architecture

## 1. Overview

Meridian Commercial Bank's Open Banking infrastructure is architected for zero-downtime operations, strict regulatory data sovereignty, and resilient multi-zone fault tolerance. The platform hosts the API Gateway, FAPI Authorization Server, Consent Management Engine, and Dynamic Sandbox Environment across three Availability Zones in AWS Europe (London - `eu-west-2`), backed by a warm standby Disaster Recovery (DR) topology in AWS Europe (Ireland - `eu-west-1`).

---

## 2. Multi-Zone Infrastructure Topology

```
                                [ External TPP Clients ]
                                           │
                   ┌───────────────────────┴───────────────────────┐
                   ▼                                               ▼
         [ Cloudflare DDoS & WAF ]                       [ Open Banking Directory ]
         (TLS 1.3 Termination, Rate Guard)              (OCSP & Trust Anchor Sync)
                   │
                   ▼
     [ AWS Route 53 / Anycast DNS ]
                   │
                   ▼
   [ AWS Network Load Balancer (NLB) ]
   (Cross-Zone Load Balancing, Port 443 TCP Passthrough for Client Certs)
                   │
      ┌────────────┼──────────────────────────┐
      │            │                          │
      ▼            ▼                          ▼
┌──────────────┐ ┌──────────────┐      ┌──────────────┐
│ Availability │ │ Availability │      │ Availability │
│ Zone 1 (AZ-1)│ │ Zone 2 (AZ-2)│      │ Zone 3 (AZ-3)│
├──────────────┤ ├──────────────┤      ├──────────────┤
│ Kong Gateway │ │ Kong Gateway │      │ Kong Gateway │
│ Pods (4-16)  │ │ Pods (4-16)  │      │ Pods (4-16)  │
├──────────────┤ ├──────────────┤      ├──────────────┤
│ FastAPI App  │ │ FastAPI App  │      │ FastAPI App  │
│ Pods (4-16)  │ │ Pods (4-16)  │      │ Pods (4-16)  │
├──────────────┤ ├──────────────┤      ├──────────────┤
│ Redis Node 1 │ │ Redis Node 2 │      │ Redis Node 3 │
│ (Leader)     │ │ (Replica)    │      │ (Replica)    │
└──────┬───────┘ └──────┬───────┘      └──────┬───────┘
       │                │                     │
       └────────────────┼─────────────────────┘
                        │
      ┌─────────────────┴─────────────────┐
      ▼                                   ▼
[ Amazon Aurora PostgreSQL ]        [ AWS Direct Connect (Dedicated 10Gbps) ]
(Multi-AZ Clustered Datastore       (Dedicated Encrypted Interconnect
for Consents, TPP Registry)          to On-Premises Temenos T24 Core)
```

---

## 3. High-Availability & Resilience Engineering

### 3.1 Kubernetes Ingress & Horizontal Pod Autoscaling (HPA)
- **Deployment Strategy**: Stateless gateway worker pods run on Amazon Elastic Kubernetes Service (EKS) v1.30.
- **HPA Thresholds**:
  - Scale Out Trigger: CPU utilization exceeds 65% OR HTTP request queue depth exceeds 250 requests per pod over a 30-second window.
  - Scale In Stabilization Window: 300 seconds cooldown to prevent flapping.
  - Pod Bounds: Minimum 12 pods (4 per AZ), scaling up to 48 pods during peak regulatory settlement windows.
- **Pod Anti-Affinity**: Strict `podAntiAffinity` rules ensure that gateway instances are distributed evenly across different underlying physical hypervisors and availability zones.

### 3.2 Redis Distributed Memory Tier
- **Topology**: Clustered Redis 7.2 with three master shards and three replicas across the three AZs.
- **Use Cases**:
  1. Token bucket and sliding window rate limiting counters.
  2. 48-hour Idempotency key locks (`x-idempotency-key`) ensuring once-and-only-once payment processing.
  3. Short-lived PAR request metadata (90-second TTL).
  4. Active OAuth access token blacklist for instant revocation.

### 3.3 Core Banking Interconnect & Temenos T24 Protection
- **AWS Direct Connect**: Redundant dual 10 Gbps private circuits connect the AWS VPC directly to Meridian's on-premises primary datacenter in London.
- **Circuit Breaker & Connection Pooling**: The gateway maintains an asynchronous connection pool to the core banking host (Temenos T24 via OFS/TAFJ interface). If the connection pool reaches 90% saturation or latency spikes above 1,500ms, the circuit breaker opens, protecting core banking operations from brownouts.

---

## 4. Disaster Recovery & Business Continuity (DR / BCP)

| Metric | Target SLA | Implementation Strategy |
| :--- | :--- | :--- |
| **Recovery Time Objective (RTO)** | **&lt; 2 Minutes** | Automated DNS failover via AWS Route 53 health probes to secondary warm standby cluster. |
| **Recovery Point Objective (RPO)** | **0 (Zero data loss)** | Multi-Region Aurora Global Database synchronous replication across London and Dublin. |
| **Regulatory Uptime Mandate** | **&gt;= 99.5%** | Measured quarterly at gateway egress; current architecture achieves **99.985%**. |

### Failover Runbook
1. **Health Check Detection**: Route 53 health checkers probe `/health` from 8 global points of presence every 10 seconds.
2. **Threshold Breach**: If London endpoints fail 3 consecutive health checks, automated failover triggers.
3. **Database Promotion**: Dublin secondary Aurora cluster is promoted to primary write leader within 30 seconds.
4. **Traffic Re-Route**: Anycast DNS automatically steers 100% of TPP ingress traffic to Dublin Network Load Balancers.
5. **Incident Notification**: Automated PagerDuty escalation alerts the on-call Site Reliability Engineering (SRE) team and Chief Compliance Officer within 5 minutes.
