# Meridian Bank: API Versioning Policy & Lifecycle Management

## 1. Executive Summary & Scheme Selection

API versioning provides contractual stability for third-party developers building mission-critical financial applications. Meridian Commercial Bank adheres to **URI-based Path Versioning** (`/v3.1/`), aligned with UK Open Banking (OBIE v3.1.x), the Berlin Group NextGenPSD2, and Australian Consumer Data Standards (CDS).

---

## 2. Versioning Scheme Comparison

| Versioning Approach | Syntax Example | Pros | Cons | Recommendation |
| :--- | :--- | :--- | :--- | :--- |
| **URI Path Versioning** | `/v3.1/accounts` | Clear, explicit routing at the gateway layer; transparent in server logs; easy browser testing. | Slight URI redundancy; requires dual route tables during transitions. | **Adopted**: De facto standard across global open banking regimes. |
| **Accept Header Versioning** | `Accept: application/vnd.bank.v3.1+json` | True REST URI persistence; content negotiation support. | Harder to debug in cURL/browser; caching complexity at edge CDNs. | Rejected for open ingress. |
| **Query Parameter Versioning** | `/accounts?version=3.1` | Simple implementation. | Fragile caching behavior; feels ad-hoc and non-standard. | Rejected. |

---

## 3. Semantic Versioning & Change Taxonomy

Meridian Bank follows Semantic Versioning 2.0.0 (`MAJOR.MINOR.PATCH`):

```
v  3  .  1  .  0
   │     │     │
   │     │     └─ PATCH: Backwards-compatible bug fixes, security patches
   │     └─────── MINOR: Backwards-compatible feature additions, optional fields
   └───────────── MAJOR: Breaking changes (field removal, structural rename)
```

### Breaking vs. Non-Breaking Change Classification

#### Non-Breaking Changes (Triggers Minor Version Bump or Patch)
- Adding new optional query parameters or request body fields.
- Adding new response properties within existing JSON envelopes.
- Adding new API endpoints or supported HTTP verbs.
- Reordering JSON properties (JSON is semantically unordered).
- Introducing new error codes that map to existing HTTP status codes.

#### Breaking Changes (Mandates Major Version Bump & Formal Deprecation Notice)
- Removing, renaming, or changing the type of any request or response field.
- Changing authentication mechanisms or required OAuth scopes.
- Changing endpoint URI paths or HTTP verbs.
- Tightening validation rules on existing request fields.
- Changing HTTP status codes for existing operational outcomes.
