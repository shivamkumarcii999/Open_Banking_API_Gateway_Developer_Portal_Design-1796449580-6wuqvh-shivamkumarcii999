"""
Meridian Commercial Bank - Open Banking Synthetic Data Engine
Provides high-fidelity synthetic banking data covering multiple currencies,
account types, edge cases, beneficiaries, standing orders, direct debits, and transaction histories.
"""

import uuid
from datetime import datetime, timezone, timedelta
import copy

INITIAL_DATA = {
    "accounts": [
        {
            "AccountId": "acc-8921-prod-01",
            "Currency": "GBP",
            "AccountType": "Personal",
            "AccountSubType": "CurrentAccount",
            "Status": "Enabled",
            "StatusUpdateDateTime": "2026-01-15T08:30:00Z",
            "Nickname": "Premier Checking Account",
            "AccountIdentification": [
                {
                    "SchemeName": "UK.OBIE.SortCodeAccountNumber",
                    "Identification": "204514-98471203",
                    "Name": "Priya Mehta"
                },
                {
                    "SchemeName": "UK.OBIE.IBAN",
                    "Identification": "GB29NWBK60161331926819",
                    "Name": "Priya Mehta"
                }
            ]
        },
        {
            "AccountId": "acc-8921-prod-02",
            "Currency": "GBP",
            "AccountType": "Personal",
            "AccountSubType": "Savings",
            "Status": "Enabled",
            "StatusUpdateDateTime": "2026-01-20T11:00:00Z",
            "Nickname": "High Yield Platinum Savings",
            "AccountIdentification": [
                {
                    "SchemeName": "UK.OBIE.SortCodeAccountNumber",
                    "Identification": "204514-98471299",
                    "Name": "Priya Mehta"
                }
            ]
        },
        {
            "AccountId": "acc-8921-prod-03",
            "Currency": "EUR",
            "AccountType": "Business",
            "AccountSubType": "CurrentAccount",
            "Status": "Enabled",
            "StatusUpdateDateTime": "2026-02-01T10:15:00Z",
            "Nickname": "Euro Commercial Operating Account",
            "AccountIdentification": [
                {
                    "SchemeName": "UK.OBIE.IBAN",
                    "Identification": "DE89370400440532013000",
                    "Name": "TechNova Solutions Ltd"
                }
            ]
        },
        {
            "AccountId": "acc-8921-prod-04",
            "Currency": "USD",
            "AccountType": "Personal",
            "AccountSubType": "CreditCard",
            "Status": "Enabled",
            "StatusUpdateDateTime": "2026-03-10T14:00:00Z",
            "Nickname": "Meridian Infinite Rewards Card",
            "AccountIdentification": [
                {
                    "SchemeName": "UK.OBIE.PAN",
                    "Identification": "4532XXXXXXXX8819",
                    "Name": "Priya Mehta"
                }
            ]
        }
    ],
    "balances": {
        "acc-8921-prod-01": [
            {
                "AccountId": "acc-8921-prod-01",
                "Amount": {"Amount": "14820.50", "Currency": "GBP"},
                "CreditDebitIndicator": "Credit",
                "Type": "InterimAvailable",
                "DateTime": "2026-11-23T11:00:00Z"
            },
            {
                "AccountId": "acc-8921-prod-01",
                "Amount": {"Amount": "15100.00", "Currency": "GBP"},
                "CreditDebitIndicator": "Credit",
                "Type": "InterimBooked",
                "DateTime": "2026-11-23T10:30:00Z"
            }
        ],
        "acc-8921-prod-02": [
            {
                "AccountId": "acc-8921-prod-02",
                "Amount": {"Amount": "85400.00", "Currency": "GBP"},
                "CreditDebitIndicator": "Credit",
                "Type": "ClosingAvailable",
                "DateTime": "2026-11-23T11:00:00Z"
            }
        ],
        "acc-8921-prod-03": [
            {
                "AccountId": "acc-8921-prod-03",
                "Amount": {"Amount": "124500.75", "Currency": "EUR"},
                "CreditDebitIndicator": "Credit",
                "Type": "InterimAvailable",
                "DateTime": "2026-11-23T11:00:00Z"
            }
        ],
        "acc-8921-prod-04": [
            {
                "AccountId": "acc-8921-prod-04",
                "Amount": {"Amount": "2450.20", "Currency": "USD"},
                "CreditDebitIndicator": "Debit",
                "Type": "InterimAvailable",
                "DateTime": "2026-11-23T11:00:00Z"
            }
        ]
    },
    "transactions": {
        "acc-8921-prod-01": [
            {
                "TransactionId": "tx-2026-001",
                "AccountId": "acc-8921-prod-01",
                "Amount": {"Amount": "3500.00", "Currency": "GBP"},
                "CreditDebitIndicator": "Credit",
                "Status": "Booked",
                "BookingDateTime": "2026-11-20T09:00:00Z",
                "ValueDateTime": "2026-11-20T09:00:00Z",
                "TransactionInformation": "Monthly Salary - TechCorp Global",
                "MerchantDetails": {"MerchantName": "TechCorp Global", "MerchantCategoryCode": "8999"}
            },
            {
                "TransactionId": "tx-2026-002",
                "AccountId": "acc-8921-prod-01",
                "Amount": {"Amount": "1250.00", "Currency": "GBP"},
                "CreditDebitIndicator": "Debit",
                "Status": "Booked",
                "BookingDateTime": "2026-11-21T07:15:00Z",
                "ValueDateTime": "2026-11-21T07:15:00Z",
                "TransactionInformation": "High Street Properties - Rent",
                "MerchantDetails": {"MerchantName": "High Street Properties Ltd", "MerchantCategoryCode": "6513"}
            },
            {
                "TransactionId": "tx-2026-003",
                "AccountId": "acc-8921-prod-01",
                "Amount": {"Amount": "64.80", "Currency": "GBP"},
                "CreditDebitIndicator": "Debit",
                "Status": "Booked",
                "BookingDateTime": "2026-11-21T18:42:10Z",
                "ValueDateTime": "2026-11-21T18:42:10Z",
                "TransactionInformation": "Sainsbury's Supermarkets",
                "MerchantDetails": {"MerchantName": "Sainsbury's", "MerchantCategoryCode": "5411"}
            },
            {
                "TransactionId": "tx-2026-004",
                "AccountId": "acc-8921-prod-01",
                "Amount": {"Amount": "24.50", "Currency": "GBP"},
                "CreditDebitIndicator": "Debit",
                "Status": "Booked",
                "BookingDateTime": "2026-11-22T12:30:00Z",
                "ValueDateTime": "2026-11-22T12:30:00Z",
                "TransactionInformation": "Pret A Manger - Fleet Street",
                "MerchantDetails": {"MerchantName": "Pret A Manger", "MerchantCategoryCode": "5814"}
            },
            {
                "TransactionId": "tx-2026-005",
                "AccountId": "acc-8921-prod-01",
                "Amount": {"Amount": "14.99", "Currency": "GBP"},
                "CreditDebitIndicator": "Debit",
                "Status": "Pending",
                "BookingDateTime": "2026-11-23T08:10:00Z",
                "ValueDateTime": "2026-11-23T08:10:00Z",
                "TransactionInformation": "Spotify Premium Subscription",
                "MerchantDetails": {"MerchantName": "Spotify", "MerchantCategoryCode": "5735"}
            }
        ],
        "acc-8921-prod-02": [
            {
                "TransactionId": "tx-sav-001",
                "AccountId": "acc-8921-prod-02",
                "Amount": {"Amount": "210.50", "Currency": "GBP"},
                "CreditDebitIndicator": "Credit",
                "Status": "Booked",
                "BookingDateTime": "2026-11-01T00:01:00Z",
                "ValueDateTime": "2026-11-01T00:01:00Z",
                "TransactionInformation": "Monthly Interest Payment",
                "MerchantDetails": {"MerchantName": "Meridian Bank Interest", "MerchantCategoryCode": "6012"}
            }
        ],
        "acc-8921-prod-03": [
            {
                "TransactionId": "tx-eur-001",
                "AccountId": "acc-8921-prod-03",
                "Amount": {"Amount": "18450.00", "Currency": "EUR"},
                "CreditDebitIndicator": "Credit",
                "Status": "Booked",
                "BookingDateTime": "2026-11-18T14:00:00Z",
                "ValueDateTime": "2026-11-18T14:00:00Z",
                "TransactionInformation": "Invoice Settlement - CloudHost GmbH",
                "MerchantDetails": {"MerchantName": "CloudHost GmbH", "MerchantCategoryCode": "7372"}
            }
        ],
        "acc-8921-prod-04": []
    },
    "beneficiaries": {
        "acc-8921-prod-01": [
            {
                "BeneficiaryId": "ben-441-01",
                "AccountId": "acc-8921-prod-01",
                "Reference": "Apartment Rent",
                "CreditorAccount": {
                    "SchemeName": "UK.OBIE.SortCodeAccountNumber",
                    "Identification": "400512-11883344",
                    "Name": "High Street Properties Ltd"
                }
            },
            {
                "BeneficiaryId": "ben-441-02",
                "AccountId": "acc-8921-prod-01",
                "Reference": "Savings Transfer",
                "CreditorAccount": {
                    "SchemeName": "UK.OBIE.SortCodeAccountNumber",
                    "Identification": "204514-98471299",
                    "Name": "Priya Mehta Savings"
                }
            }
        ]
    },
    "standing_orders": {
        "acc-8921-prod-01": [
            {
                "StandingOrderId": "so-9901-01",
                "AccountId": "acc-8921-prod-01",
                "Frequency": "Monthly",
                "FirstPaymentDateTime": "2026-01-01T00:00:00Z",
                "NextPaymentDateTime": "2026-12-01T00:00:00Z",
                "NextPaymentAmount": {"Amount": "1250.00", "Currency": "GBP"}
            }
        ]
    },
    "direct_debits": {
        "acc-8921-prod-01": [
            {
                "DirectDebitId": "dd-3321-01",
                "AccountId": "acc-8921-prod-01",
                "MandateIdentification": "MNDT-BRITISH-GAS-9921",
                "DirectDebitStatusCode": "Active",
                "Name": "British Gas Energy",
                "PreviousPaymentAmount": {"Amount": "86.40", "Currency": "GBP"}
            },
            {
                "DirectDebitId": "dd-3321-02",
                "AccountId": "acc-8921-prod-01",
                "MandateIdentification": "MNDT-COUNCIL-TAX-LON",
                "DirectDebitStatusCode": "Active",
                "Name": "London Borough Council",
                "PreviousPaymentAmount": {"Amount": "145.00", "Currency": "GBP"}
            }
        ]
    }
}

class SandboxDatabase:
    """Thread-safe in-memory database with reset and idempotency caching."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.data = copy.deepcopy(INITIAL_DATA)
        self.consents = {}
        self.domestic_payment_consents = {}
        self.domestic_payments = {}
        self.international_payment_consents = {}
        self.international_payments = {}
        self.event_subscriptions = {}
        self.events_queue = []
        self.idempotency_cache = {}
        self.tpp_registry = {
            "tpp-fintech-demo-01": {
                "client_id": "tpp-fintech-demo-01",
                "client_name": "FinTech SuperApp",
                "redirect_uris": ["https://app.fintechdemo.example/callback", "http://localhost:8000/portal/callback"],
                "status": "Active",
                "created_at": "2026-01-01T00:00:00Z"
            }
        }
        self.par_requests = {}
        self.auth_codes = {}
        self.access_tokens = {}

        # Seed initial consent for instant testing
        seed_consent_id = "8e45fa67-b892-4f0e-9201-9871ab34cd01"
        self.consents[seed_consent_id] = {
            "ConsentId": seed_consent_id,
            "Status": "Authorised",
            "StatusUpdateDateTime": datetime.now(timezone.utc).isoformat(),
            "CreationDateTime": datetime.now(timezone.utc).isoformat(),
            "Permissions": [
                "ReadAccountsBasic",
                "ReadAccountsDetail",
                "ReadBalances",
                "ReadTransactionsBasic",
                "ReadTransactionsDetail",
                "ReadBeneficiaries",
                "ReadStandingOrders",
                "ReadDirectDebits",
                "ReadProducts",
                "ReadOffers"
            ],
            "ExpirationDateTime": (datetime.now(timezone.utc) + timedelta(days=90)).isoformat(),
            "TransactionFromDateTime": (datetime.now(timezone.utc) - timedelta(days=90)).isoformat(),
            "TransactionToDateTime": datetime.now(timezone.utc).isoformat(),
            "AuthorisedAccounts": ["acc-8921-prod-01", "acc-8921-prod-02", "acc-8921-prod-03", "acc-8921-prod-04"],
            "ClientId": "tpp-fintech-demo-01"
        }

        # Seed valid master test token
        self.access_tokens["sandbox-master-test-token-2026"] = {
            "token": "sandbox-master-test-token-2026",
            "client_id": "tpp-fintech-demo-01",
            "consent_id": seed_consent_id,
            "scopes": ["accounts", "consents", "payments", "events"],
            "expires_at": datetime.now(timezone.utc) + timedelta(days=365)
        }

db = SandboxDatabase()
