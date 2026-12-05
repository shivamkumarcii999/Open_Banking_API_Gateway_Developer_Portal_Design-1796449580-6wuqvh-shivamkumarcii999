# Meridian Bank Open Banking: Developer Getting Started Guide

## Zero to First API Call in Under 30 Minutes

Welcome to the Meridian Commercial Bank Open Banking Developer Portal. This tutorial guides you from initial registration to executing your first live API call against the Meridian Sandbox environment.

---

## Prerequisites
1. **A registered Client ID**: For testing in sandbox, you can use pre-configured test credentials:
   - `client_id`: `tpp-fintech-demo-01`
   - `redirect_uri`: `http://localhost:8000/portal/callback`
2. **Master Test Token**: For instant zero-setup calls, the sandbox includes a pre-authorized test token:
   - `Authorization: Bearer sandbox-master-test-token-2026`
3. **Mandatory Headers**:
   - `x-fapi-financial-id`: `meridian-bank-uk-001`
   - `x-fapi-interaction-id`: RFC 4122 UUID v4 for correlation tracking

---

## 4-Step Integration Workflow

### Step 1: Register Account Access Consent
The TPP initiates a consent resource defining the permissions requested from the customer:

```http
POST /v3.1/consents HTTP/1.1
Host: sandbox.api.meridianbank.example
Authorization: Bearer sandbox-master-test-token-2026
x-fapi-financial-id: meridian-bank-uk-001
x-fapi-interaction-id: c3a42fa7-7c08-41ec-bce6-32ec79bdfb12
x-idempotency-key: e81b17b2-4d43-4f93-8472-a7209930f306
Content-Type: application/json

{
  "Data": {
    "Permissions": [
      "ReadAccountsDetail",
      "ReadBalances",
      "ReadTransactionsDetail"
    ],
    "ExpirationDateTime": "2026-12-31T23:59:59Z"
  },
  "Risk": {}
}
```

**Expected Response**: HTTP 201 Created containing `ConsentId`: `8e45fa67-b892-4f0e-9201-9871ab34cd01` and status `AwaitingAuthorisation`.

---

### Step 2: Customer Consent Authorization
Redirect the customer's browser to the Meridian bank authorization screen:
```
http://localhost:8000/oauth/authorize?client_id=tpp-fintech-demo-01&scope=accounts&redirect_uri=http://localhost:8000/portal/callback
```
The customer performs Strong Customer Authentication (SCA) and clicks **"Authorize & Proceed"**, returning an authorization code.

---

### Step 3: Token Exchange with PKCE
Trade the authorization code for a FAPI sender-constrained token:

```http
POST /oauth/token HTTP/1.1
Host: sandbox.api.meridianbank.example
Content-Type: application/json

{
  "grant_type": "client_credentials",
  "client_id": "tpp-fintech-demo-01"
}
```

---

### Step 4: Make Your First API Call (List Consented Accounts)

#### Python 3 (Requests)
```python
import requests
import uuid

BASE_URL = "http://127.0.0.1:8000/v3.1"
HEADERS = {
    "Authorization": "Bearer sandbox-master-test-token-2026",
    "x-fapi-financial-id": "meridian-bank-uk-001",
    "x-fapi-interaction-id": str(uuid.uuid4()),
    "Accept": "application/json"
}

# 1. Fetch consented accounts
response = requests.get(f"{BASE_URL}/accounts", headers=HEADERS)
data = response.json()
print("Status Code:", response.status_code)
print("Consented Accounts:", data["Data"]["Account"])

# 2. Query balances for the premier account
account_id = data["Data"]["Account"][0]["AccountId"]
bal_response = requests.get(f"{BASE_URL}/accounts/{account_id}/balances", headers=HEADERS)
print("Balances:", bal_response.json()["Data"]["Balance"])
```

#### Node.js (Axios)
```javascript
const axios = require('axios');
const crypto = require('crypto');

async function main() {
  const headers = {
    'Authorization': 'Bearer sandbox-master-test-token-2026',
    'x-fapi-financial-id': 'meridian-bank-uk-001',
    'x-fapi-interaction-id': crypto.randomUUID(),
    'Accept': 'application/json'
  };

  const res = await axios.get('http://127.0.0.1:8000/v3.1/accounts', { headers });
  console.log('HTTP Status:', res.status);
  console.log('Accounts:', res.data.Data.Account);
}

main().catch(console.error);
```

#### Java 17+ (HttpClient)
```java
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.UUID;

public class MeridianOpenBankingClient {
    public static void main(String[] args) throws Exception {
        HttpClient client = HttpClient.newHttpClient();
        HttpRequest request = HttpRequest.newBuilder()
            .uri(URI.create("http://127.0.0.1:8000/v3.1/accounts"))
            .header("Authorization", "Bearer sandbox-master-test-token-2026")
            .header("x-fapi-financial-id", "meridian-bank-uk-001")
            .header("x-fapi-interaction-id", UUID.randomUUID().toString())
            .GET()
            .build();

        HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());
        System.out.println("Status: " + response.statusCode());
        System.out.println("Payload: " + response.body());
    }
}
```

#### cURL
```bash
curl -X GET "http://127.0.0.1:8000/v3.1/accounts" \
  -H "Authorization: Bearer sandbox-master-test-token-2026" \
  -H "x-fapi-financial-id: meridian-bank-uk-001" \
  -H "x-fapi-interaction-id: $(uuidgen)" \
  -H "Accept: application/json"
```
