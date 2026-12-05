# Meridian Bank: API Deprecation & Sunset Policy

## 1. Deprecation Lifecycle & Regulatory Guardrails

Abrupt API modifications break production financial integrations. Meridian Bank enforces a formal, phased deprecation lifecycle with a **mandatory minimum 6-month notice period** prior to decommissioning any API version.

```
[ Active GA Version ] ──> [ Deprecation Notice (Month 0) ] ──> [ Dual Running (Months 0-6) ] ──> [ Sunset / 410 Gone (Month 6+) ]
```

---

## 2. Machine-Readable Sunset Headers (RFC 8594)

From the moment an API version enters deprecation, every HTTP response emitted by the gateway includes machine-readable headers enabling automated alerting in TPP CI/CD pipelines:

```http
HTTP/1.1 200 OK
Deprecation: @1735689599
Sunset: Wed, 31 Dec 2025 23:59:59 GMT
Link: <https://api.meridianbank.example/v4.0/accounts>; rel="successor-version"
Link: <https://developer.meridianbank.example/docs/migrations/v3-to-v4>; rel="deprecation"
```

- **`Deprecation`**: The Unix timestamp or date when the API was formally marked deprecated.
- **`Sunset`**: The definitive UTC timestamp after which the API will cease to respond to requests.
- **`Link rel="successor-version"`**: Direct URI to the new target API endpoint.

---

## 3. Communication Protocol & Developer Notifications

1. **Changelog Announcement (Day 0)**: Detailed notice published on the Developer Portal Changelog with full field-by-field migration mapping.
2. **Direct Developer Outreach (Day 0, Day 60, Day 120, Day 150)**: Automated email notifications sent to all registered TPP technical contacts.
3. **Usage Monitoring & Direct Phone Outreach (Day 150)**: Gateway analytics identify TPPs still issuing traffic to the deprecated endpoint; Developer Relations conducts direct outreach to assist migration.
4. **Brownout Simulation (Day 165 - 170)**: 1-hour planned outages during non-business hours to help TPPs verify that their systems detect the pending sunset.

---

## 4. Sunset Enforcement (HTTP 410 Gone)

Following the expiration of the 6-month dual-running period, the gateway decommission policy transitions to hard sunset:
- All incoming requests return **HTTP 410 Gone**.
- The response body points directly to the successor documentation and migration guide:

```json
{
  "Code": "OBEX.Version.Gone",
  "Id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "Message": "API version v3.0 has reached end-of-life and was permanently sunset on 2025-12-31. Please migrate to v3.1.",
  "Path": "Gateway.VersionLifecycle",
  "Url": "https://developer.meridianbank.example/docs/migrations/v3-to-v4"
}
```
