# Day 3: OpenAPI 3.0 Specifications (Accounts & Consent)

## Objectives & Work Completed
- Authored production-grade OpenAPI 3.0.3 specification for Consent Management (`docs/api-specs/openapi-consents.yaml`) covering `POST /consents`, `GET /consents/{id}`, and `DELETE /consents/{id}`.
- Authored OpenAPI 3.0.3 specification for Accounts Information Service (`docs/api-specs/openapi-accounts.yaml`) covering all 7 mandatory AIS endpoints: accounts, balances, transactions, beneficiaries, standing orders, and direct debits.
- Defined all reusable components: Account, Balance, Transaction, Beneficiary, StandingOrder, DirectDebit, ErrorResponse, and standard Open Banking envelope structures (`Data`, `Links`, `Meta`).
- Added FAPI headers (`x-fapi-interaction-id`, `x-fapi-financial-id`, `x-idempotency-key`) and standard OAuth2 security schemes.
