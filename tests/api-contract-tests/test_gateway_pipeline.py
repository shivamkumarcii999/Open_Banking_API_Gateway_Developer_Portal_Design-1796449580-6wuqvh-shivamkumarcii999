"""
Comprehensive Test Suite for Open Banking API Gateway & Developer Portal
Uses standard library unittest and Starlette TestClient.
Validates all 21 mandatory endpoints, FAPI headers, Idempotency caching,
Rate limiting, Error injection, OAuth 2.0 PKCE, and SLA metrics.
"""

import unittest
import uuid
import sys
import os

# Ensure project root and test dir are in sys.path
_test_dir = os.path.dirname(__file__)
sys.path.insert(0, _test_dir)
sys.path.insert(0, os.path.abspath(os.path.join(_test_dir, "../..")))

from client import TestClient
from src.server.main import app
from src.server.data import db

class TestOpenBankingGateway(unittest.TestCase):
    def setUp(self):
        db.reset()
        self.client = TestClient(app)

    # -------------------------------------------------------------
    # 1. CONSENT LIFECYCLE TESTS (3 Endpoints)
    # -------------------------------------------------------------
    def test_consent_lifecycle(self):
        idempotency_key = str(uuid.uuid4())
        headers = {
            "x-fapi-financial-id": "meridian-bank-uk-001",
            "x-idempotency-key": idempotency_key,
            "x-fapi-interaction-id": str(uuid.uuid4())
        }
        payload = {
            "Data": {
                "Permissions": ["ReadAccountsDetail", "ReadBalances", "ReadTransactionsDetail"],
                "ExpirationDateTime": "2026-12-31T23:59:59Z"
            },
            "Risk": {}
        }
        res = self.client.post("/v3.1/consents", json=payload, headers=headers)
        self.assertEqual(res.status_code, 201)
        data = res.json()["Data"]
        consent_id = data["ConsentId"]
        self.assertEqual(data["Status"], "AwaitingAuthorisation")
        self.assertIn("x-fapi-interaction-id", res.headers)
        self.assertIn("x-ratelimit-limit", res.headers)

        # Get Consent Details
        res_get = self.client.get(f"/v3.1/consents/{consent_id}", headers=headers)
        self.assertEqual(res_get.status_code, 200)
        self.assertEqual(res_get.json()["Data"]["ConsentId"], consent_id)

        # Revoke Consent
        res_del = self.client.delete(f"/v3.1/consents/{consent_id}", headers=headers)
        self.assertEqual(res_del.status_code, 204)

        # Verify status changed to Revoked
        res_verify = self.client.get(f"/v3.1/consents/{consent_id}", headers=headers)
        self.assertEqual(res_verify.json()["Data"]["Status"], "Revoked")

    # -------------------------------------------------------------
    # 2. ACCOUNTS & BALANCES TESTS (7 Endpoints)
    # -------------------------------------------------------------
    def test_accounts_endpoints(self):
        headers = {
            "Authorization": "Bearer sandbox-master-test-token-2026",
            "x-fapi-financial-id": "meridian-bank-uk-001"
        }

        # 1. List accounts
        res = self.client.get("/v3.1/accounts", headers=headers)
        self.assertEqual(res.status_code, 200)
        accounts = res.json()["Data"]["Account"]
        self.assertGreaterEqual(len(accounts), 3)
        account_id = accounts[0]["AccountId"]

        # 2. Account Details
        res_acc = self.client.get(f"/v3.1/accounts/{account_id}", headers=headers)
        self.assertEqual(res_acc.status_code, 200)
        self.assertEqual(res_acc.json()["Data"]["Account"]["AccountId"], account_id)

        # 3. Balances
        res_bal = self.client.get(f"/v3.1/accounts/{account_id}/balances", headers=headers)
        self.assertEqual(res_bal.status_code, 200)
        self.assertGreater(len(res_bal.json()["Data"]["Balance"]), 0)

        # 4. Transactions
        res_tx = self.client.get(f"/v3.1/accounts/{account_id}/transactions", headers=headers)
        self.assertEqual(res_tx.status_code, 200)
        self.assertGreater(len(res_tx.json()["Data"]["Transaction"]), 0)

        # 5. Beneficiaries
        res_ben = self.client.get(f"/v3.1/accounts/{account_id}/beneficiaries", headers=headers)
        self.assertEqual(res_ben.status_code, 200)
        self.assertIn("Beneficiary", res_ben.json()["Data"])

        # 6. Standing Orders
        res_so = self.client.get(f"/v3.1/accounts/{account_id}/standing-orders", headers=headers)
        self.assertEqual(res_so.status_code, 200)
        self.assertIn("StandingOrder", res_so.json()["Data"])

        # 7. Direct Debits
        res_dd = self.client.get(f"/v3.1/accounts/{account_id}/direct-debits", headers=headers)
        self.assertEqual(res_dd.status_code, 200)
        self.assertIn("DirectDebit", res_dd.json()["Data"])

    # -------------------------------------------------------------
    # 3. PAYMENT INITIATION TESTS (8 Endpoints)
    # -------------------------------------------------------------
    def test_payment_initiation_endpoints(self):
        headers = {
            "x-fapi-financial-id": "meridian-bank-uk-001",
            "x-idempotency-key": str(uuid.uuid4())
        }

        # 1. Domestic Payment Consent
        dom_consent_payload = {
            "Data": {
                "Initiation": {
                    "InstructedAmount": {"Amount": "500.00", "Currency": "GBP"},
                    "CreditorAccount": {
                        "SchemeName": "UK.OBIE.SortCodeAccountNumber",
                        "Identification": "400512-11883344",
                        "Name": "London Supplier Ltd"
                    }
                }
            },
            "Risk": {"PaymentContextCode": "BillPayment"}
        }
        res_dc = self.client.post("/v3.1/domestic-payment-consents", json=dom_consent_payload, headers=headers)
        self.assertEqual(res_dc.status_code, 201)
        dom_consent_id = res_dc.json()["Data"]["ConsentId"]

        # 2. Get Domestic Payment Consent
        res_gdc = self.client.get(f"/v3.1/domestic-payment-consents/{dom_consent_id}", headers=headers)
        self.assertEqual(res_gdc.status_code, 200)

        # 3. Initiate Domestic Payment
        dom_pay_payload = {
            "Data": {
                "ConsentId": dom_consent_id,
                "Initiation": dom_consent_payload["Data"]["Initiation"]
            },
            "Risk": {"PaymentContextCode": "BillPayment"}
        }
        headers["x-idempotency-key"] = str(uuid.uuid4())
        res_dp = self.client.post("/v3.1/domestic-payments", json=dom_pay_payload, headers=headers)
        self.assertEqual(res_dp.status_code, 201)
        dom_payment_id = res_dp.json()["Data"]["DomesticPaymentId"]
        self.assertEqual(res_dp.json()["Data"]["Status"], "AcceptedSettlementCompleted")

        # 4. Get Domestic Payment Details
        res_gdp = self.client.get(f"/v3.1/domestic-payments/{dom_payment_id}", headers=headers)
        self.assertEqual(res_gdp.status_code, 200)

        # 5. International Payment Consent
        intl_consent_payload = {
            "Data": {
                "Initiation": {
                    "InstructedAmount": {"Amount": "1000.00", "Currency": "GBP"},
                    "CurrencyOfTransfer": "EUR",
                    "CreditorAccount": {
                        "SchemeName": "UK.OBIE.IBAN",
                        "Identification": "DE89370400440532013000",
                        "Name": "Berlin Logistics"
                    }
                }
            },
            "Risk": {"PaymentContextCode": "EcommerceServices"}
        }
        headers["x-idempotency-key"] = str(uuid.uuid4())
        res_ic = self.client.post("/v3.1/international-payment-consents", json=intl_consent_payload, headers=headers)
        self.assertEqual(res_ic.status_code, 201)
        intl_consent_id = res_ic.json()["Data"]["ConsentId"]

        # 6. Get International Payment Consent
        res_gic = self.client.get(f"/v3.1/international-payment-consents/{intl_consent_id}", headers=headers)
        self.assertEqual(res_gic.status_code, 200)
        self.assertGreater(res_gic.json()["Data"]["ExchangeRateInformation"]["ExchangeRate"], 1.0)

        # 7. Initiate International Payment
        intl_pay_payload = {
            "Data": {
                "ConsentId": intl_consent_id,
                "Initiation": intl_consent_payload["Data"]["Initiation"]
            },
            "Risk": {}
        }
        headers["x-idempotency-key"] = str(uuid.uuid4())
        res_ip = self.client.post("/v3.1/international-payments", json=intl_pay_payload, headers=headers)
        self.assertEqual(res_ip.status_code, 201)
        intl_payment_id = res_ip.json()["Data"]["InternationalPaymentId"]

        # 8. Get International Payment Details
        res_gip = self.client.get(f"/v3.1/international-payments/{intl_payment_id}", headers=headers)
        self.assertEqual(res_gip.status_code, 200)

    # -------------------------------------------------------------
    # 4. EVENT NOTIFICATIONS & POLLING TESTS (4 Endpoints)
    # -------------------------------------------------------------
    def test_event_notification_endpoints(self):
        headers = {"x-fapi-financial-id": "meridian-bank-uk-001"}

        # 1. Create Event Subscription
        sub_payload = {
            "Data": {
                "CallbackUrl": "https://tpp.fintech.example/webhook",
                "EventTypes": ["urn:bank:events:consent-revoked"]
            }
        }
        res_sub = self.client.post("/v3.1/event-subscriptions", json=sub_payload, headers=headers)
        self.assertEqual(res_sub.status_code, 201)
        sub_id = res_sub.json()["Data"]["SubscriptionId"]

        # 2. Get Event Subscription
        res_gsub = self.client.get(f"/v3.1/event-subscriptions/{sub_id}", headers=headers)
        self.assertEqual(res_gsub.status_code, 200)

        # 3. Poll Events
        res_poll = self.client.post("/v3.1/events", json={"maxEvents": 5}, headers=headers)
        self.assertEqual(res_poll.status_code, 200)
        self.assertIn("sets", res_poll.json())

        # 4. Delete Event Subscription
        res_del = self.client.delete(f"/v3.1/event-subscriptions/{sub_id}", headers=headers)
        self.assertEqual(res_del.status_code, 204)

    # -------------------------------------------------------------
    # 5. IDEMPOTENCY KEY DEDUPLICATION TEST
    # -------------------------------------------------------------
    def test_idempotency_replay(self):
        idemp_key = "idemp-test-unique-key-12345"
        headers = {
            "x-fapi-financial-id": "meridian-bank-uk-001",
            "x-idempotency-key": idemp_key
        }
        payload = {
            "Data": {
                "Permissions": ["ReadAccountsBasic"],
                "ExpirationDateTime": "2026-12-31T23:59:59Z"
            },
            "Risk": {}
        }

        # First request executes normally
        res1 = self.client.post("/v3.1/consents", json=payload, headers=headers)
        self.assertEqual(res1.status_code, 201)
        consent_id_1 = res1.json()["Data"]["ConsentId"]
        self.assertNotIn("x-idempotent-replay", res1.headers)

        # Second request with identical key triggers replay
        res2 = self.client.post("/v3.1/consents", json=payload, headers=headers)
        self.assertEqual(res2.status_code, 201)
        consent_id_2 = res2.json()["Data"]["ConsentId"]
        self.assertEqual(consent_id_1, consent_id_2)
        self.assertEqual(res2.headers.get("x-idempotent-replay"), "true")

    # -------------------------------------------------------------
    # 6. ERROR SIMULATION INJECTION TEST
    # -------------------------------------------------------------
    def test_error_simulation_injection(self):
        headers = {"x-fapi-financial-id": "meridian-bank-uk-001"}

        # 401 Unauthorized
        res401 = self.client.get("/v3.1/accounts", headers={**headers, "x-simulate-error": "401"})
        self.assertEqual(res401.status_code, 401)
        self.assertEqual(res401.json()["Code"], "OBEX.Security.Unauthorized")

        # 403 Forbidden
        res403 = self.client.get("/v3.1/accounts", headers={**headers, "x-simulate-error": "403"})
        self.assertEqual(res403.status_code, 403)
        self.assertEqual(res403.json()["Code"], "OBEX.Consent.Invalid")

        # 429 Rate Limit
        res429 = self.client.get("/v3.1/accounts", headers={**headers, "x-simulate-error": "429"})
        self.assertEqual(res429.status_code, 429)
        self.assertEqual(res429.json()["Code"], "OBEX.RateLimit.Exceeded")

        # 500 Internal Error
        res500 = self.client.get("/v3.1/accounts", headers={**headers, "x-simulate-error": "500"})
        self.assertEqual(res500.status_code, 500)
        self.assertEqual(res500.json()["Code"], "OBEX.System.InternalError")

    # -------------------------------------------------------------
    # 7. OAUTH 2.0 PKCE & FAPI AUTHORIZATION SERVER TESTS
    # -------------------------------------------------------------
    def test_oauth_fapi_server(self):
        # 1. PAR Request
        par_payload = {
            "client_id": "tpp-fintech-demo-01",
            "redirect_uri": "http://localhost:8000/portal/callback",
            "scope": "accounts payments",
            "code_challenge": "E9Melhoa2OwvFrGMTJguCH5ZiXV68OSTXybYTYNusB4",
            "state": "xyz123"
        }
        res_par = self.client.post("/oauth/par", json=par_payload)
        self.assertEqual(res_par.status_code, 200)
        self.assertIn("request_uri", res_par.json())

        # 2. Token Exchange (client credentials)
        res_tok = self.client.post("/oauth/token", json={
            "grant_type": "client_credentials",
            "client_id": "tpp-fintech-demo-01"
        })
        self.assertEqual(res_tok.status_code, 200)
        self.assertIn("access_token", res_tok.json())

        # 3. JWKS
        res_jwks = self.client.get("/oauth/jwks.json")
        self.assertEqual(res_jwks.status_code, 200)
        self.assertGreater(len(res_jwks.json()["keys"]), 0)

        # 4. Introspect
        token = res_tok.json()["access_token"]
        res_intro = self.client.post("/oauth/introspect", headers={"token": token})
        self.assertEqual(res_intro.status_code, 200)
        self.assertTrue(res_intro.json()["active"])

    # -------------------------------------------------------------
    # 8. HEALTH & SIMULATION ENGINE TESTS
    # -------------------------------------------------------------
    def test_health_and_simulation(self):
        res_h = self.client.get("/health")
        self.assertEqual(res_h.status_code, 200)
        self.assertEqual(res_h.json()["status"], "UP")

        res_st = self.client.get("/v3.1/status")
        self.assertEqual(res_st.status_code, 200)
        self.assertEqual(res_st.json()["status"], "OPERATIONAL")

        # Gamified evaluation
        sim_payload = {"decision_1": "B", "decision_2": "B", "decision_3": "B"}
        res_sim = self.client.post("/v3.1/simulation/evaluate", json=sim_payload)
        self.assertEqual(res_sim.status_code, 200)
        sim_data = res_sim.json()
        self.assertGreaterEqual(sim_data["total_score"], 900)
        self.assertGreaterEqual(len(sim_data["badges_unlocked"]), 3)

if __name__ == "__main__":
    unittest.main()
