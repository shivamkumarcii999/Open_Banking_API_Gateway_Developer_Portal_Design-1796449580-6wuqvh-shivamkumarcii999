# Meridian Bank: Open Banking Authentication & FAPI 1.0 Advanced Guide

## 1. Overview of Security Requirements

Meridian Commercial Bank enforces the **Financial-grade API (FAPI) 1.0 Advanced Security Profile** across all external Open Banking endpoints. All integrations require:
- Mutual Transport Layer Security (mTLS) with trusted client certificates (RFC 8705).
- Authorization Code Flow with PKCE (RFC 7636).
- Pushed Authorization Requests (PAR - RFC 9126).
- Sender-constrained Holder-of-Key access tokens.

---

## 2. Generating Sandbox X.509 Client Certificates

In the production environment, certificates must be issued by an authorized regulatory CA (OBWAC from the UK Open Banking Directory, or eIDAS QWAC from a Qualified Trust Service Provider).

In the **Sandbox environment**, self-signed certificates or test Open Banking certificates are accepted.

### OpenSSL Certificate Generation Commands

```bash
# 1. Generate 2048-bit RSA Private Key
openssl genrsa -out tpp-private-key.pem 2048

# 2. Generate Certificate Signing Request (CSR) with TPP Organization metadata
openssl req -new -key tpp-private-key.pem -out tpp-cert-request.csr \
  -subj "/C=GB/O=FinTech SuperApp Ltd/OU=OpenBanking/CN=tpp-fintech-demo-01"

# 3. Generate Self-Signed X.509 Transport Certificate (Valid for 365 Days)
openssl x509 -req -days 365 -in tpp-cert-request.csr -signkey tpp-private-key.pem -out tpp-client-cert.pem

# 4. Compute SHA-256 Certificate Thumbprint for Token Binding
openssl x509 -in tpp-client-cert.pem -outform DER | openssl dgst -sha256 -binary | openssl base64 | tr '+/' '-_' | tr -d '='
```

---

## 3. Step-by-Step FAPI Authorization Flow

### Step 1: Pushed Authorization Request (PAR)
Submit the authorization request directly to the backchannel endpoint:

```bash
curl -X POST "http://127.0.0.1:8000/oauth/par" \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "tpp-fintech-demo-01",
    "response_type": "code",
    "redirect_uri": "http://localhost:8000/portal/callback",
    "scope": "accounts payments",
    "code_challenge": "E9Melhoa2OwvFrGMTJguCH5ZiXV68OSTXybYTYNusB4",
    "code_challenge_method": "S256",
    "state": "state-random-99120",
    "consent_id": "8e45fa67-b892-4f0e-9201-9871ab34cd01"
  }'
```

**Response**:
```json
{
  "request_uri": "urn:ietf:params:oauth:request_uri:8e45fa67-b892-4f0e-9201-9871ab34cd01",
  "expires_in": 90
}
```

### Step 2: Customer Authorization Redirect
Direct customer to:
`http://localhost:8000/oauth/authorize?client_id=tpp-fintech-demo-01&request_uri=urn:ietf:params:oauth:request_uri:...`

### Step 3: Authorization Code Exchange
Exchange the code for the sender-constrained token:

```bash
curl -X POST "http://127.0.0.1:8000/oauth/token" \
  -H "Content-Type: application/json" \
  -d '{
    "grant_type": "authorization_code",
    "client_id": "tpp-fintech-demo-01",
    "code": "auth_code_xyz123",
    "code_verifier": "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk",
    "redirect_uri": "http://localhost:8000/portal/callback"
  }'
```

---

## 4. Token Management Best Practices

1. **Token Caching**: Cache tokens locally in a secure key store (Vault / KMS) keyed by `consent_id`. Do not request a new token for each API call.
2. **Pre-emptive Refresh**: Check token expiration (`expires_in`). Refresh the token 5 minutes before expiration to avoid 401 errors during active customer requests.
3. **Revocation Cleanup**: When receiving an event notification `urn:bank:events:consent-revoked`, immediately purge all cached tokens associated with that `consent_id`.

---

## 5. Troubleshooting FAQ

**Q: Why am I receiving `401 Unauthorized: Invalid certificate thumbprint`?**
A: Under FAPI Holder-of-Key rules, the certificate used during the mTLS handshake must match the certificate presented during token issuance. Ensure your client uses the identical certificate for both calls.

**Q: Why does my PAR request expire before the customer finishes login?**
A: Per FAPI RFC 9126, `request_uri` is intentionally short-lived (90 seconds). Initiate the PAR call immediately before redirecting the customer.

**Q: Can I use basic auth instead of client certificates in Sandbox?**
A: Yes! For quick prototyping, Meridian Sandbox supports client credentials grant with pre-seeded bearer tokens (`sandbox-master-test-token-2026`).
