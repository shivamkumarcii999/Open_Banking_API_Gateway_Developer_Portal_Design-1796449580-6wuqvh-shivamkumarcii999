# Meridian Bank: Open Banking Error Code Taxonomy & Diagnostic Reference

## 1. Structured Problem Details (RFC 7807)

All Meridian Bank Open Banking APIs return structured JSON error payloads adhering to RFC 7807 Problem Details and UK OBIE standard error conventions:

```json
{
  "Code": "OBEX.Field.Missing",
  "Id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "Message": "Required header [x-fapi-financial-id] is missing or invalid.",
  "Path": "Headers.x-fapi-financial-id",
  "Url": "https://developer.meridianbank.example/errors/OBEX.Field.Missing"
}
```

---

## 2. Comprehensive Error Code Matrix

| Error Code | HTTP Status | Description | Root Cause | Corrective Action |
| :--- | :--- | :--- | :--- | :--- |
| **`OBEX.Field.Missing`** | `400 Bad Request` | Mandatory field or header omitted. | Request omitted `x-fapi-financial-id`, `x-idempotency-key`, or required JSON property. | Supply the missing field matching OpenAPI 3.0 schema rules. |
| **`OBEX.Field.Invalid`** | `400 Bad Request` | Field format or value constraint violated. | Currency code is not 3 capital letters (`^[A-Z]{3}$`), or date is not ISO 8601. | Check formatting regex constraints. |
| **`OBEX.Security.Unauthorized`** | `401 Unauthorized` | Missing, expired, or invalid OAuth token. | Bearer token was expired or signed by an untrusted key. | Refresh the token using `POST /oauth/token`. |
| **`OBEX.Certificate.Mismatch`** | `401 Unauthorized` | FAPI Holder-of-Key thumbprint mismatch. | Client cert thumbprint does not match the `cnf` claim inside the token. | Use the same private key and cert presented during token issuance. |
| **`OBEX.Consent.Invalid`** | `403 Forbidden` | Consent boundary check failed. | Consent is revoked, expired, or lacks the necessary permission (e.g. `ReadTransactionsDetail`). | Direct customer through a fresh consent journey. |
| **`OBEX.Consent.AccountMismatch`**| `403 Forbidden` | Access to unconsented account. | TPP attempted to query an `accountId` not selected by the customer. | Restrict queries strictly to `AuthorisedAccounts` returned in the consent resource. |
| **`OBEX.Resource.NotFound`** | `404 Not Found` | Target resource UUID does not exist. | Account ID, Consent ID, or Payment ID not found in database. | Verify the identifier using collection list endpoints. |
| **`OBEX.RateLimit.Exceeded`** | `429 Too Many Requests` | Token bucket quota exhausted. | Request volume exceeded tiered limit (300 req/min for accounts, 60 req/min for payments). | Read the `Retry-After` header and implement exponential backoff. |
| **`OBEX.Payment.Rejected`** | `400 Bad Request` | Payment rejected by clearing engine. | Insufficient debtor funds or debtor account blocked. | Check account balance before initiating payment order. |
| **`OBEX.System.InternalError`** | `500 Server Error` | Unexpected backend or core failure. | Temenos T24 connector timeout or circuit breaker trip. | Check status page; retry with exponential jitter. |

---

## 3. Diagnostic Examples & Corrected Requests

### Scenario 1: Resolving `OBEX.Field.Missing`

#### Failed Request:
```http
POST /v3.1/consents HTTP/1.1
Host: sandbox.api.meridianbank.example
Authorization: Bearer sandbox-master-test-token-2026
Content-Type: application/json

{"Data": {"Permissions": ["ReadAccountsBasic"]}}
```

#### Diagnostic Error Response:
```json
{
  "Code": "OBEX.Field.Missing",
  "Id": "3491fa12-58cc-4372-a567-0e02b2c3d479",
  "Message": "Required header [x-fapi-financial-id] is missing.",
  "Path": "Headers.x-fapi-financial-id",
  "Url": "https://developer.meridianbank.example/errors/OBEX.Field.Missing"
}
```

#### Corrected Request:
```http
POST /v3.1/consents HTTP/1.1
Host: sandbox.api.meridianbank.example
Authorization: Bearer sandbox-master-test-token-2026
x-fapi-financial-id: meridian-bank-uk-001
x-idempotency-key: e81b17b2-4d43-4f93-8472-a7209930f306
Content-Type: application/json

{
  "Data": {
    "Permissions": ["ReadAccountsBasic"],
    "ExpirationDateTime": "2026-12-31T23:59:59Z"
  },
  "Risk": {}
}
```

---

### Scenario 2: Resolving `OBEX.RateLimit.Exceeded` (HTTP 429)

#### Response Headers:
```http
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1700000060
Retry-After: 30
```

#### Client Exponential Backoff Implementation (Python):
```python
import time
import requests

def make_call_with_backoff(url, headers, max_retries=3):
    for attempt in range(max_retries):
        res = requests.get(url, headers=headers)
        if res.status_code == 429:
            retry_after = int(res.headers.get("Retry-After", 2 ** attempt))
            print(f"Rate limited! Backing off for {retry_after}s...")
            time.sleep(retry_after)
            continue
        return res
    raise Exception("Exceeded max retry attempts.")
```
