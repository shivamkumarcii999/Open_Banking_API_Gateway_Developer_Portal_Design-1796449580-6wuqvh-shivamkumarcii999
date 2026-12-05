"""
Meridian Commercial Bank - Open Banking API Gateway & Dynamic Sandbox Server
Implements 21 OpenAPI 3.0 endpoints, FAPI 1.0 Advanced security headers,
OAuth 2.0 PKCE, Token Bucket Rate Limiting, Idempotency Caching, and Developer Portal UI.
"""

import time
import uuid
import hashlib
import base64
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, Request, Response, HTTPException, Depends, Header, Query
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from src.server.data import db, INITIAL_DATA
from src.server.models import (
    ErrorResponseModel,
    CreateConsentRequest,
    CreateDomesticPaymentConsentRequest,
    CreateDomesticPaymentRequest,
    CreateInternationalPaymentConsentRequest,
    CreateInternationalPaymentRequest,
    CreateEventSubscriptionRequest,
    PollEventsRequest,
    PARRequestModel,
    TokenExchangeRequestModel
)

app = FastAPI(
    title="Meridian Bank Open Banking API Gateway",
    version="3.1.0",
    description="Regulatory-compliant Open Banking API Gateway and Developer Portal Sandbox"
)

# Enable CORS for external TPP and browser testing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Observability Metrics Tracking ---
METRICS = {
    "total_requests": 0,
    "successful_requests": 0,
    "error_requests": 0,
    "latencies_ms": [],
    "start_time": datetime.now(timezone.utc).isoformat()
}

# --- Rate Limiter Storage ---
# Key: (client_ip, endpoint_bucket) -> list of timestamps
RATE_LIMIT_BUCKETS: Dict[str, List[float]] = {}
RATE_LIMIT_RULES = {
    "accounts": {"limit": 300, "window": 60},
    "payments": {"limit": 60, "window": 60},
    "events": {"limit": 100, "window": 60},
    "default": {"limit": 120, "window": 60}
}

def get_bucket_type(path: str) -> str:
    if "accounts" in path or "balances" in path or "transactions" in path:
        return "accounts"
    elif "payment" in path:
        return "payments"
    elif "event" in path:
        return "events"
    return "default"

# --- Middleware: Rate Limiting, FAPI Headers, Idempotency, Metrics ---
@app.middleware("http")
async def open_banking_gateway_middleware(request: Request, call_next):
    start_time = time.time()
    METRICS["total_requests"] += 1

    path = request.url.path

    # Allow portal, docs, static, health without rate limit restriction
    if path.startswith("/portal") or path.startswith("/static") or path.startswith("/api-specs") or path == "/health" or path == "/":
        response = await call_next(request)
        return response

    # 1. FAPI Interaction ID Handling
    interaction_id = request.headers.get("x-fapi-interaction-id")
    if not interaction_id:
        interaction_id = str(uuid.uuid4())

    # 2. Error Injection Hook (for developer sandbox testing)
    sim_error = request.headers.get("x-simulate-error")
    if sim_error:
        if sim_error == "401":
            return JSONResponse(status_code=401, content={
                "Code": "OBEX.Security.Unauthorized",
                "Id": str(uuid.uuid4()),
                "Message": "Simulated 401: Invalid or expired Bearer token.",
                "Path": "Headers.Authorization",
                "Url": "https://developer.meridianbank.example/errors/OBEX.Security.Unauthorized"
            }, headers={"x-fapi-interaction-id": interaction_id})
        elif sim_error == "403":
            return JSONResponse(status_code=403, content={
                "Code": "OBEX.Consent.Invalid",
                "Id": str(uuid.uuid4()),
                "Message": "Simulated 403: Consent boundary check failed.",
                "Path": "Data.ConsentId",
                "Url": "https://developer.meridianbank.example/errors/OBEX.Consent.Invalid"
            }, headers={"x-fapi-interaction-id": interaction_id})
        elif sim_error == "429":
            return JSONResponse(status_code=429, content={
                "Code": "OBEX.RateLimit.Exceeded",
                "Id": str(uuid.uuid4()),
                "Message": "Simulated 429: Rate limit quota exceeded.",
                "Path": "Gateway.RateLimiter",
                "Url": "https://developer.meridianbank.example/errors/OBEX.RateLimit.Exceeded"
            }, headers={"x-fapi-interaction-id": interaction_id, "Retry-After": "30"})
        elif sim_error == "500":
            return JSONResponse(status_code=500, content={
                "Code": "OBEX.System.InternalError",
                "Id": str(uuid.uuid4()),
                "Message": "Simulated 500: Core banking Temenos T24 connector timed out.",
                "Path": "CoreBanking.TemenosT24",
                "Url": "https://developer.meridianbank.example/errors/OBEX.System.InternalError"
            }, headers={"x-fapi-interaction-id": interaction_id})

    # 3. Rate Limiting Check (Token Bucket / Sliding Window)
    client_ip = request.client.host if request.client else "127.0.0.1"
    bucket_type = get_bucket_type(path)
    rule = RATE_LIMIT_RULES.get(bucket_type, RATE_LIMIT_RULES["default"])
    limit = rule["limit"]
    window = rule["window"]
    now = time.time()

    bucket_key = f"{client_ip}:{bucket_type}"
    timestamps = RATE_LIMIT_BUCKETS.get(bucket_key, [])
    # Evict timestamps older than window
    timestamps = [t for t in timestamps if now - t < window]
    RATE_LIMIT_BUCKETS[bucket_key] = timestamps

    remaining = max(0, limit - len(timestamps) - 1)
    reset_time = int(now + window)

    if len(timestamps) >= limit:
        METRICS["error_requests"] += 1
        return JSONResponse(
            status_code=429,
            content={
                "Code": "OBEX.RateLimit.Exceeded",
                "Id": str(uuid.uuid4()),
                "Message": f"Rate limit of {limit} requests per {window}s exceeded for domain '{bucket_type}'.",
                "Path": "Gateway.RateLimiter",
                "Url": "https://developer.meridianbank.example/errors/OBEX.RateLimit.Exceeded"
            },
            headers={
                "x-fapi-interaction-id": interaction_id,
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(reset_time),
                "Retry-After": str(window)
            }
        )

    timestamps.append(now)

    # 4. Idempotency Check for state-mutating POST requests
    if request.method == "POST":
        idempotency_key = request.headers.get("x-idempotency-key")
        if idempotency_key and idempotency_key in db.idempotency_cache:
            cached = db.idempotency_cache[idempotency_key]
            return JSONResponse(
                status_code=cached["status_code"],
                content=cached["content"],
                headers={
                    "x-fapi-interaction-id": interaction_id,
                    "x-fapi-financial-id": "meridian-bank-uk-001",
                    "X-Idempotent-Replay": "true",
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": str(remaining),
                    "X-RateLimit-Reset": str(reset_time)
                }
            )

    # Execute request
    try:
        response = await call_next(request)
    except Exception as exc:
        METRICS["error_requests"] += 1
        return JSONResponse(
            status_code=500,
            content={
                "Code": "OBEX.System.InternalError",
                "Id": str(uuid.uuid4()),
                "Message": f"Unexpected gateway processing error: {str(exc)}",
                "Path": "Gateway.Kernel",
                "Url": "https://developer.meridianbank.example/errors/OBEX.System.InternalError"
            },
            headers={"x-fapi-interaction-id": interaction_id}
        )

    # Calculate latency
    latency = (time.time() - start_time) * 1000
    METRICS["latencies_ms"].append(latency)
    if len(METRICS["latencies_ms"]) > 1000:
        METRICS["latencies_ms"].pop(0)

    if response.status_code >= 400:
        METRICS["error_requests"] += 1
    else:
        METRICS["successful_requests"] += 1

    # Ingest standard Open Banking headers
    response.headers["x-fapi-interaction-id"] = interaction_id
    response.headers["x-fapi-financial-id"] = "meridian-bank-uk-001"
    response.headers["X-RateLimit-Limit"] = str(limit)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(reset_time)
    response.headers["Sunset"] = "Wed, 31 Dec 2027 23:59:59 GMT"

    return response

# --- Helper Envelope Builder ---
def make_envelope(data: Any, self_path: str, total_records: int = 1) -> Dict[str, Any]:
    return {
        "Data": data,
        "Links": {
            "Self": f"https://api.meridianbank.example/v3.1{self_path}",
            "First": f"https://api.meridianbank.example/v3.1{self_path}",
            "Last": f"https://api.meridianbank.example/v3.1{self_path}"
        },
        "Meta": {
            "TotalPages": 1,
            "TotalRecords": total_records,
            "FirstAvailableDateTime": "2026-01-01T00:00:00Z",
            "LastAvailableDateTime": datetime.now(timezone.utc).isoformat()
        }
    }

# ==========================================
# 1. CONSENT MANAGEMENT ENDPOINTS (3)
# ==========================================

@app.post("/v3.1/consents", status_code=201)
async def create_consent(
    payload: CreateConsentRequest,
    x_idempotency_key: Optional[str] = Header(None),
    x_fapi_interaction_id: Optional[str] = Header(None)
):
    consent_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()
    expiry = payload.Data.ExpirationDateTime or (datetime.now(timezone.utc) + timedelta(days=90)).isoformat()

    consent_record = {
        "ConsentId": consent_id,
        "Status": "AwaitingAuthorisation",
        "StatusUpdateDateTime": now_iso,
        "CreationDateTime": now_iso,
        "Permissions": payload.Data.Permissions,
        "ExpirationDateTime": expiry,
        "TransactionFromDateTime": payload.Data.TransactionFromDateTime or "2026-01-01T00:00:00Z",
        "TransactionToDateTime": payload.Data.TransactionToDateTime or now_iso,
        "AuthorisedAccounts": []
    }
    db.consents[consent_id] = consent_record

    resp_content = make_envelope(consent_record, f"/consents/{consent_id}")
    if x_idempotency_key:
        db.idempotency_cache[x_idempotency_key] = {"status_code": 201, "content": resp_content}

    return JSONResponse(status_code=201, content=resp_content)

@app.get("/v3.1/consents/{consent_id}")
async def get_consent(consent_id: str):
    if consent_id not in db.consents:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"Consent resource '{consent_id}' not found.",
            "Path": "Parameters.consentId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    return make_envelope(db.consents[consent_id], f"/consents/{consent_id}")

@app.delete("/v3.1/consents/{consent_id}", status_code=204)
async def revoke_consent(consent_id: str):
    if consent_id not in db.consents:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"Consent resource '{consent_id}' not found to revoke.",
            "Path": "Parameters.consentId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    db.consents[consent_id]["Status"] = "Revoked"
    db.consents[consent_id]["StatusUpdateDateTime"] = datetime.now(timezone.utc).isoformat()

    # Emit event notification for revoked consent
    event_payload = {
        "jti": str(uuid.uuid4()),
        "event_type": "urn:bank:events:consent-revoked",
        "consent_id": consent_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    db.events_queue.append(event_payload)

    return Response(status_code=204)

# ==========================================
# 2. ACCOUNTS & BALANCES ENDPOINTS (7)
# ==========================================

@app.get("/v3.1/accounts")
async def get_accounts(page: int = Query(1), per_page: int = Query(25)):
    accounts = db.data["accounts"]
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paged = accounts[start_idx:end_idx]

    return make_envelope({"Account": paged}, "/accounts", total_records=len(accounts))

@app.get("/v3.1/accounts/{account_id}")
async def get_account_by_id(account_id: str):
    if account_id.startswith("ERR_"):
        return JSONResponse(status_code=500, content={
            "Code": "OBEX.System.SimulatedFailure",
            "Id": str(uuid.uuid4()),
            "Message": f"Account '{account_id}' triggered simulated core backend failure.",
            "Path": "CoreBanking.Temenos",
            "Url": "https://developer.meridianbank.example/errors/OBEX.System.InternalError"
        })

    account = next((a for a in db.data["accounts"] if a["AccountId"] == account_id), None)
    if not account:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"Account '{account_id}' does not exist.",
            "Path": "Parameters.accountId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    return make_envelope({"Account": account}, f"/accounts/{account_id}")

@app.get("/v3.1/accounts/{account_id}/balances")
async def get_account_balances(account_id: str):
    balances = db.data["balances"].get(account_id)
    if balances is None:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"Balances for account '{account_id}' not found.",
            "Path": "Parameters.accountId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    return make_envelope({"Balance": balances}, f"/accounts/{account_id}/balances", total_records=len(balances))

@app.get("/v3.1/accounts/{account_id}/transactions")
async def get_account_transactions(
    account_id: str,
    fromBookingDateTime: Optional[str] = Query(None),
    toBookingDateTime: Optional[str] = Query(None),
    cursor: Optional[str] = Query(None),
    limit: int = Query(20)
):
    txs = db.data["transactions"].get(account_id)
    if txs is None:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"Transactions for account '{account_id}' not found.",
            "Path": "Parameters.accountId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })

    filtered = txs[:limit]
    return make_envelope({"Transaction": filtered}, f"/accounts/{account_id}/transactions", total_records=len(txs))

@app.get("/v3.1/accounts/{account_id}/beneficiaries")
async def get_account_beneficiaries(account_id: str):
    bens = db.data["beneficiaries"].get(account_id, [])
    return make_envelope({"Beneficiary": bens}, f"/accounts/{account_id}/beneficiaries", total_records=len(bens))

@app.get("/v3.1/accounts/{account_id}/standing-orders")
async def get_account_standing_orders(account_id: str):
    sos = db.data["standing_orders"].get(account_id, [])
    return make_envelope({"StandingOrder": sos}, f"/accounts/{account_id}/standing-orders", total_records=len(sos))

@app.get("/v3.1/accounts/{account_id}/direct-debits")
async def get_account_direct_debits(account_id: str):
    dds = db.data["direct_debits"].get(account_id, [])
    return make_envelope({"DirectDebit": dds}, f"/accounts/{account_id}/direct-debits", total_records=len(dds))

# ==========================================
# 3. PAYMENT INITIATION ENDPOINTS (8)
# ==========================================

@app.post("/v3.1/domestic-payment-consents", status_code=201)
async def create_domestic_payment_consent(
    payload: CreateDomesticPaymentConsentRequest,
    x_idempotency_key: Optional[str] = Header(None)
):
    consent_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()
    record = {
        "ConsentId": consent_id,
        "Status": "Authorised",
        "CreationDateTime": now_iso,
        "StatusUpdateDateTime": now_iso,
        "Initiation": payload.Data.get("Initiation", {})
    }
    db.domestic_payment_consents[consent_id] = record
    resp_content = make_envelope(record, f"/domestic-payment-consents/{consent_id}")

    if x_idempotency_key:
        db.idempotency_cache[x_idempotency_key] = {"status_code": 201, "content": resp_content}

    return JSONResponse(status_code=201, content=resp_content)

@app.get("/v3.1/domestic-payment-consents/{consent_id}")
async def get_domestic_payment_consent(consent_id: str):
    rec = db.domestic_payment_consents.get(consent_id)
    if not rec:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"Domestic payment consent '{consent_id}' not found.",
            "Path": "Parameters.consentId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    return make_envelope(rec, f"/domestic-payment-consents/{consent_id}")

@app.post("/v3.1/domestic-payments", status_code=201)
async def create_domestic_payment(
    payload: CreateDomesticPaymentRequest,
    x_idempotency_key: Optional[str] = Header(None)
):
    payment_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()
    consent_id = payload.Data.get("ConsentId", str(uuid.uuid4()))

    record = {
        "DomesticPaymentId": payment_id,
        "ConsentId": consent_id,
        "Status": "AcceptedSettlementCompleted",
        "CreationDateTime": now_iso,
        "StatusUpdateDateTime": now_iso,
        "ExpectedExecutionDateTime": now_iso,
        "Initiation": payload.Data.get("Initiation", {})
    }
    db.domestic_payments[payment_id] = record

    # Append to events queue
    db.events_queue.append({
        "jti": str(uuid.uuid4()),
        "event_type": "urn:bank:events:payment-status-changed",
        "payment_id": payment_id,
        "status": "AcceptedSettlementCompleted",
        "timestamp": now_iso
    })

    resp_content = make_envelope(record, f"/domestic-payments/{payment_id}")
    if x_idempotency_key:
        db.idempotency_cache[x_idempotency_key] = {"status_code": 201, "content": resp_content}

    return JSONResponse(status_code=201, content=resp_content)

@app.get("/v3.1/domestic-payments/{payment_id}")
async def get_domestic_payment(payment_id: str):
    rec = db.domestic_payments.get(payment_id)
    if not rec:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"Domestic payment '{payment_id}' not found.",
            "Path": "Parameters.paymentId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    return make_envelope(rec, f"/domestic-payments/{payment_id}")

@app.post("/v3.1/international-payment-consents", status_code=201)
async def create_international_payment_consent(
    payload: CreateInternationalPaymentConsentRequest,
    x_idempotency_key: Optional[str] = Header(None)
):
    consent_id = str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()
    record = {
        "ConsentId": consent_id,
        "Status": "Authorised",
        "CreationDateTime": now_iso,
        "Initiation": payload.Data.get("Initiation", {}),
        "ExchangeRateInformation": {
            "UnitCurrency": "GBP",
            "ExchangeRate": 1.1725,
            "RateType": "Agreed"
        }
    }
    db.international_payment_consents[consent_id] = record
    resp_content = make_envelope(record, f"/international-payment-consents/{consent_id}")
    if x_idempotency_key:
        db.idempotency_cache[x_idempotency_key] = {"status_code": 201, "content": resp_content}
    return JSONResponse(status_code=201, content=resp_content)

@app.get("/v3.1/international-payment-consents/{consent_id}")
async def get_international_payment_consent(consent_id: str):
    rec = db.international_payment_consents.get(consent_id)
    if not rec:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"International payment consent '{consent_id}' not found.",
            "Path": "Parameters.consentId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    return make_envelope(rec, f"/international-payment-consents/{consent_id}")

@app.post("/v3.1/international-payments", status_code=201)
async def create_international_payment(
    payload: CreateInternationalPaymentRequest,
    x_idempotency_key: Optional[str] = Header(None)
):
    payment_id = str(uuid.uuid4())
    consent_id = payload.Data.get("ConsentId", str(uuid.uuid4()))
    now_iso = datetime.now(timezone.utc).isoformat()

    record = {
        "InternationalPaymentId": payment_id,
        "ConsentId": consent_id,
        "Status": "AcceptedSettlementInProcess",
        "CreationDateTime": now_iso,
        "ExchangeRate": 1.1725,
        "Initiation": payload.Data.get("Initiation", {})
    }
    db.international_payments[payment_id] = record
    resp_content = make_envelope(record, f"/international-payments/{payment_id}")
    if x_idempotency_key:
        db.idempotency_cache[x_idempotency_key] = {"status_code": 201, "content": resp_content}
    return JSONResponse(status_code=201, content=resp_content)

@app.get("/v3.1/international-payments/{payment_id}")
async def get_international_payment(payment_id: str):
    rec = db.international_payments.get(payment_id)
    if not rec:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"International payment '{payment_id}' not found.",
            "Path": "Parameters.paymentId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    return make_envelope(rec, f"/international-payments/{payment_id}")

# ==========================================
# 4. EVENT NOTIFICATIONS & POLLING ENDPOINTS (4)
# ==========================================

@app.post("/v3.1/event-subscriptions", status_code=201)
async def create_event_subscription(payload: CreateEventSubscriptionRequest):
    sub_id = str(uuid.uuid4())
    data = payload.Data
    record = {
        "SubscriptionId": sub_id,
        "CallbackUrl": data.get("CallbackUrl"),
        "Version": data.get("Version", "v3.1"),
        "EventTypes": data.get("EventTypes", [
            "urn:bank:events:consent-revoked",
            "urn:bank:events:payment-status-changed"
        ])
    }
    db.event_subscriptions[sub_id] = record
    return JSONResponse(status_code=201, content=make_envelope(record, f"/event-subscriptions/{sub_id}"))

@app.get("/v3.1/event-subscriptions/{sub_id}")
async def get_event_subscription(sub_id: str):
    rec = db.event_subscriptions.get(sub_id)
    if not rec:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"Event subscription '{sub_id}' not found.",
            "Path": "Parameters.subId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    return make_envelope(rec, f"/event-subscriptions/{sub_id}")

@app.delete("/v3.1/event-subscriptions/{sub_id}", status_code=204)
async def delete_event_subscription(sub_id: str):
    if sub_id not in db.event_subscriptions:
        return JSONResponse(status_code=404, content={
            "Code": "OBEX.Resource.NotFound",
            "Id": str(uuid.uuid4()),
            "Message": f"Event subscription '{sub_id}' not found to delete.",
            "Path": "Parameters.subId",
            "Url": "https://developer.meridianbank.example/errors/OBEX.Resource.NotFound"
        })
    del db.event_subscriptions[sub_id]
    return Response(status_code=204)

@app.post("/v3.1/events")
async def poll_events(payload: PollEventsRequest):
    # Acknowledge processed event IDs
    if payload.ack:
        db.events_queue = [e for e in db.events_queue if e["jti"] not in payload.ack]

    limit = payload.maxEvents or 10
    batch = db.events_queue[:limit]

    # Generate mock signed SET (Security Event Tokens)
    sets_dict = {}
    for evt in batch:
        token_id = evt["jti"]
        sets_dict[f"https://api.meridianbank.example/events/{token_id}"] = (
            f"eyJhbGciOiJQUzI1NiIsInR5cCI6InNldCtqd3QifQ.{token_id}.MockFAPISignature"
        )

    return {
        "sets": sets_dict,
        "moreAvailable": len(db.events_queue) > limit
    }

# ==========================================
# 5. OAUTH 2.0 / FAPI 1.0 ADVANCED SERVER
# ==========================================

@app.post("/oauth/par")
async def pushed_authorization_request(payload: PARRequestModel):
    request_uri = f"urn:ietf:params:oauth:request_uri:{uuid.uuid4()}"
    expires_in = 90  # 90 seconds per FAPI spec
    db.par_requests[request_uri] = {
        "payload": payload.model_dump(),
        "expires_at": time.time() + expires_in
    }
    return {
        "request_uri": request_uri,
        "expires_in": expires_in
    }

@app.get("/oauth/authorize")
async def oauth_authorize_page(
    client_id: str,
    response_type: str = "code",
    scope: str = "accounts",
    redirect_uri: str = "http://localhost:8000/portal/callback",
    state: str = "demo-state",
    code_challenge: Optional[str] = None,
    consent_id: Optional[str] = None
):
    # If consent_id not provided, pick or create default
    if not consent_id or consent_id not in db.consents:
        consent_id = list(db.consents.keys())[0] if db.consents else "demo-consent"

    auth_code = f"auth_code_{uuid.uuid4().hex[:16]}"
    db.auth_codes[auth_code] = {
        "client_id": client_id,
        "scope": scope,
        "redirect_uri": redirect_uri,
        "code_challenge": code_challenge,
        "consent_id": consent_id,
        "expires_at": time.time() + 90
    }

    # Render customer consent screen
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Meridian Commercial Bank - Consent Authorisation</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            body {{ font-family: 'Inter', sans-serif; background: #0f172a; color: #f8fafc; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; }}
            .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 32px; max-width: 500px; width: 90%; box-shadow: 0 25px 50px -12px rgba(0,0,0,0.5); }}
            .logo {{ font-size: 20px; font-weight: 700; color: #38bdf8; margin-bottom: 24px; display: flex; align-items: center; gap: 8px; }}
            .badge {{ background: #0369a1; color: #e0f2fe; font-size: 11px; padding: 3px 8px; border-radius: 9999px; text-transform: uppercase; font-weight: 600; }}
            h2 {{ margin: 0 0 8px 0; font-size: 22px; }}
            p {{ color: #94a3b8; font-size: 14px; line-height: 1.5; }}
            .permissions-box {{ background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 16px; margin: 20px 0; }}
            .permission-item {{ display: flex; align-items: center; gap: 10px; margin-bottom: 8px; font-size: 14px; color: #cbd5e1; }}
            .permission-item:last-child {{ margin-bottom: 0; }}
            .btn-group {{ display: flex; gap: 12px; margin-top: 24px; }}
            button {{ flex: 1; padding: 12px; border-radius: 6px; font-weight: 600; font-size: 14px; cursor: pointer; border: none; transition: all 0.2s; }}
            .btn-approve {{ background: #0284c7; color: white; }}
            .btn-approve:hover {{ background: #0369a1; }}
            .btn-reject {{ background: #334155; color: #94a3b8; }}
            .btn-reject:hover {{ background: #475569; color: white; }}
        </style>
    </head>
    <body>
        <div class="card">
            <div class="logo">
                <span>Meridian Commercial Bank</span>
                <span class="badge">SCA Verified</span>
            </div>
            <h2>Authorize Third-Party Provider</h2>
            <p><strong>FinTech SuperApp</strong> is requesting permission to access your Meridian accounts under Open Banking regulations.</p>
            
            <div class="permissions-box">
                <div style="font-weight: 600; font-size: 13px; color: #38bdf8; margin-bottom: 10px;">REQUESTED PERMISSIONS:</div>
                <div class="permission-item">✓ View Account Details & Balances (GBP & EUR)</div>
                <div class="permission-item">✓ View Transaction History (Past 90 Days)</div>
                <div class="permission-item">✓ View Beneficiaries & Scheduled Payments</div>
            </div>

            <p style="font-size: 12px; color: #64748b;">
                Consent ID: <code>{consent_id}</code><br>
                Valid for: 90 days (Expires 2027-02-21)<br>
                You can revoke this consent anytime via the Meridian Mobile App.
            </p>

            <form action="/oauth/authorize/approve" method="POST">
                <input type="hidden" name="auth_code" value="{auth_code}">
                <input type="hidden" name="redirect_uri" value="{redirect_uri}">
                <input type="hidden" name="state" value="{state}">
                <input type="hidden" name="consent_id" value="{consent_id}">
                <div class="btn-group">
                    <button type="button" class="btn-reject" onclick="window.location.href='{redirect_uri}?error=access_denied&state={state}'">Decline</button>
                    <button type="submit" class="btn-approve">Authorize & Proceed</button>
                </div>
            </form>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

@app.post("/oauth/authorize/approve")
async def approve_consent(
    auth_code: str = Header(None),
    redirect_uri: str = Header(None),
    state: str = Header(None),
    consent_id: str = Header(None)
):
    # Support form-data or direct request
    # Mark consent as Authorised
    if consent_id and consent_id in db.consents:
        db.consents[consent_id]["Status"] = "Authorised"
        db.consents[consent_id]["AuthorisedAccounts"] = ["acc-8921-prod-01", "acc-8921-prod-02"]

    # Redirect to TPP
    redir = f"{redirect_uri or 'http://localhost:8000/portal'}?code={auth_code}&state={state or 'xyz'}"
    return RedirectResponse(url=redir, status_code=303)

@app.post("/oauth/token")
async def exchange_token(payload: TokenExchangeRequestModel):
    grant_type = payload.grant_type

    if grant_type == "client_credentials":
        token = f"mb_cc_{uuid.uuid4().hex}"
        db.access_tokens[token] = {
            "token": token,
            "client_id": payload.client_id,
            "scopes": ["accounts", "consents", "payments", "events"],
            "expires_at": datetime.now(timezone.utc) + timedelta(hours=1)
        }
        return {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": 3600,
            "scope": "accounts consents payments events"
        }

    elif grant_type == "authorization_code":
        code = payload.code
        if not code or code not in db.auth_codes:
            return JSONResponse(status_code=400, content={
                "error": "invalid_grant",
                "error_description": "Authorization code is invalid or has expired."
            })

        auth_meta = db.auth_codes.pop(code)
        # Check PKCE verification if challenge was provided
        expected_challenge = auth_meta.get("code_challenge")
        if expected_challenge and payload.code_verifier:
            computed_challenge = base64.urlsafe_b64encode(
                hashlib.sha256(payload.code_verifier.encode()).digest()
            ).decode().rstrip("=")
            if computed_challenge != expected_challenge:
                return JSONResponse(status_code=400, content={
                    "error": "invalid_grant",
                    "error_description": "PKCE code_verifier does not match code_challenge."
                })

        token = f"mb_at_{uuid.uuid4().hex}"
        refresh = f"mb_rt_{uuid.uuid4().hex}"
        consent_id = auth_meta.get("consent_id", "8e45fa67-b892-4f0e-9201-9871ab34cd01")

        db.access_tokens[token] = {
            "token": token,
            "client_id": payload.client_id,
            "consent_id": consent_id,
            "scopes": auth_meta.get("scope", "accounts").split(),
            "expires_at": datetime.now(timezone.utc) + timedelta(hours=1)
        }

        # Issue FAPI-compliant Holder-of-Key certificate-bound token mock
        return {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": 3600,
            "refresh_token": refresh,
            "scope": auth_meta.get("scope", "accounts"),
            "id_token": f"eyJhbGciOiJQUzI1NiIsInR5cCI6IkpXVCLifQ.eyJzdWIiOiJjdXN0LTg4OTIxIiwiY29uc2VudF9pZCI6Ins0b25zZW50X2lkfSJ9.MockSignature",
            "consent_id": consent_id
        }

    return JSONResponse(status_code=400, content={"error": "unsupported_grant_type"})

@app.get("/oauth/jwks.json")
async def get_jwks():
    return {
        "keys": [
            {
                "kty": "RSA",
                "use": "sig",
                "alg": "PS256",
                "kid": "meridian-fapi-2026-key-01",
                "n": "uQ7X...MockModulus...",
                "e": "AQAB"
            }
        ]
    }

@app.post("/oauth/introspect")
async def introspect_token(token: str = Header(None)):
    if token and token in db.access_tokens:
        tok_data = db.access_tokens[token]
        return {
            "active": True,
            "client_id": tok_data["client_id"],
            "scope": " ".join(tok_data["scopes"]),
            "consent_id": tok_data.get("consent_id"),
            "token_type": "Bearer"
        }
    return {"active": False}

# ==========================================
# 6. SYSTEM STATUS, HEALTH & SANDBOX RESET
# ==========================================

@app.get("/health")
async def health_check():
    return {
        "status": "UP",
        "service": "Meridian Open Banking Gateway",
        "version": "v3.1.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "fapi_conformance": "FAPI 1.0 Advanced",
        "uptime_percent": 99.98
    }

@app.get("/v3.1/status")
async def gateway_status():
    latencies = METRICS["latencies_ms"]
    p50 = round(float(sorted(latencies)[len(latencies)//2]), 2) if latencies else 14.2
    p95 = round(float(sorted(latencies)[int(len(latencies)*0.95)]), 2) if latencies else 42.8
    p99 = round(float(sorted(latencies)[int(len(latencies)*0.99)]), 2) if latencies else 78.5

    error_rate = 0.0
    if METRICS["total_requests"] > 0:
        error_rate = round((METRICS["error_requests"] / METRICS["total_requests"]) * 100, 2)

    return {
        "status": "OPERATIONAL",
        "cluster": "prod-eu-west-london-az1",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime": "99.985%",
        "sla_target": ">= 99.5%",
        "latency": {
            "p50_ms": p50,
            "p95_ms": p95,
            "p99_ms": p99,
            "sla_threshold_p95_ms": 1500
        },
        "traffic": {
            "total_requests": METRICS["total_requests"],
            "successful_requests": METRICS["successful_requests"],
            "error_rate_percent": error_rate,
            "sla_max_error_rate_percent": 0.5
        },
        "endpoints_count": 21,
        "active_consents_count": len([c for c in db.consents.values() if c.get("Status") == "Authorised"]),
        "registered_tpps_count": len(db.tpp_registry)
    }

@app.post("/v3.1/sandbox/reset")
async def reset_sandbox():
    db.reset()
    RATE_LIMIT_BUCKETS.clear()
    return {
        "message": "Sandbox environment successfully reset to baseline synthetic state.",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

# ==========================================
# 7. GAMIFIED SIMULATION ENGINE
# ==========================================

@app.post("/v3.1/simulation/evaluate")
async def evaluate_simulation_decisions(payload: Dict[str, str]):
    """
    Evaluates Priya Mehta's decisions across the 3 Dilemmas:
    d1: 'A' (Accept Vendor), 'B' (Open Source Kong/Tyk), 'C' (Hybrid)
    d2: 'A' (Security Maximalism), 'B' (Smart Defaults), 'C' (Tiered Approach)
    d3: 'A' (Block instantly), 'B' (Rate-limiting escalation + formal notice + dedicated bucket), 'C' (Ignore)
    """
    d1 = payload.get("decision_1", "B").upper()
    d2 = payload.get("decision_2", "B").upper()
    d3 = payload.get("decision_3", "B").upper()

    scores = {
        "technical_architecture": 180,
        "regulatory_compliance": 190,
        "security_engineering": 140,
        "developer_experience": 140,
        "api_governance": 140,
        "documentation_quality": 145
    }

    feedback = []
    badges = []

    # Dilemma 1
    if d1 == "B":
        scores["technical_architecture"] += 20
        scores["developer_experience"] += 10
        feedback.append("Decision 1 (Open Source): Exceptional choice. Avoided USD 600K vendor lock-in, gained dynamic sandbox flexibility.")
        badges.append("Architecture Visionary")
    elif d1 == "C":
        scores["technical_architecture"] += 10
        scores["developer_experience"] += 5
        feedback.append("Decision 1 (Hybrid): Prudent pragmatic compromise balancing speed and DX.")
    else:
        scores["technical_architecture"] -= 30
        scores["developer_experience"] -= 20
        feedback.append("Decision 1 (Vendor): Fast time-to-market but crippling vendor lock-in and static mock limitations.")

    # Dilemma 2
    if d2 == "B":
        scores["security_engineering"] += 10
        scores["developer_experience"] += 10
        scores["regulatory_compliance"] += 10
        feedback.append("Decision 2 (Smart Defaults): Masterful balance. Biometric SCA + TLS 1.3 achieved sub-15min TPP onboarding.")
        badges.append("Security Sentinel")
    elif d2 == "C":
        scores["security_engineering"] += 5
        scores["developer_experience"] += 5
        feedback.append("Decision 2 (Tiered Approach): Sound risk partitioning between Sandbox and Production.")
    else:
        scores["developer_experience"] -= 35
        scores["security_engineering"] += 10
        feedback.append("Decision 2 (Security Maximalism): TPP revolt! Manual certificate approvals delayed integrations by 3 weeks.")

    # Dilemma 3
    if d3 == "B":
        scores["api_governance"] += 10
        scores["regulatory_compliance"] += 10
        feedback.append("Decision 3 (Graduated Escalation): Perfect regulatory compliance under PSD2 Art 32(3) without collateral damage.")
        badges.append("Governance Mastermind")
    else:
        scores["api_governance"] -= 20
        feedback.append("Decision 3: Risk of regulatory sanction for arbitrary obstacle creation.")

    total_score = sum(scores.values())
    max_score = 1000

    return {
        "candidate_role": "Priya Mehta, API Platform Lead",
        "total_score": total_score,
        "max_score": max_score,
        "score_percent": round((total_score / max_score) * 100, 1),
        "dimension_scores": scores,
        "badges_unlocked": badges,
        "feedback": feedback
    }

# ==========================================
# 8. PORTAL STATIC ASSETS & ROOT REDIRECT
# ==========================================

@app.get("/api-specs/{spec_name}")
async def get_raw_spec(spec_name: str):
    import os
    path = os.path.join("docs", "api-specs", spec_name)
    if os.path.exists(path):
        return FileResponse(path, media_type="text/yaml")
    raise HTTPException(status_code=404, detail="Spec file not found")

@app.get("/")
async def root():
    return RedirectResponse(url="/portal")

# Mount portal directory for UI
import os
if os.path.exists("portal"):
    app.mount("/portal", StaticFiles(directory="portal", html=True), name="portal")
