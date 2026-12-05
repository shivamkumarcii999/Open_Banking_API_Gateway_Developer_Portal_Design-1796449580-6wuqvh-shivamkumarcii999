# Global Open Banking Regulatory Landscape: Comparative Analysis

## 1. Executive Summary

Open Banking represents a regulatory paradigm shift from proprietary, siloed banking architectures toward interoperable, consumer-centric financial ecosystems. Across jurisdictions, the unifying principle is data sovereignty: consumer financial data belongs to the consumer, not the financial institution. However, the legal instruments, technical architectures, trust models, and security profiles vary substantially across major regimes.

This document presents a rigorous comparative analysis of four benchmark frameworks:
1. **European Union: Revised Payment Services Directive (PSD2)**
2. **United Kingdom: UK Open Banking Standard (OBIE / CMA Order)**
3. **India: Account Aggregator (AA) Framework (RBI / Sahamati)**
4. **Australia: Consumer Data Right (CDR / ACCC)**

---

## 2. Multi-Dimensional Comparative Matrix

| Dimension | European Union (PSD2) | United Kingdom (OBIE) | India Account Aggregator (AA) | Australia Consumer Data Right (CDR) |
| :--- | :--- | :--- | :--- | :--- |
| **Primary Regulator** | European Banking Authority (EBA) / National Competent Authorities (NCAs) | Competition and Markets Authority (CMA) / Financial Conduct Authority (FCA) | Reserve Bank of India (RBI) / Sahamati Collective | Australian Competition & Consumer Commission (ACCC) / OAIC |
| **Legislative Scope** | Payment Accounts (Current accounts, digital wallets) | CMA9 Mandated Banks + Voluntary Institutions; Payment & Savings | All financial data (Banking, mutual funds, insurance, pensions, GST) | Cross-sector (Open Banking first, expanding to Energy and Telco) |
| **Security & Cryptographic Profile** | eIDAS QWAC (Transport mTLS) & QSEAL (Message signing) | Open Banking Directory certificates (OBWAC/OBSEAL) + FAPI 1.0 Advanced | PKIC / XML-DSig digitally signed JSON consent artefacts; End-to-End Payload Encryption | FAPI 1.0 Advanced mandatory (mTLS / DPoP, PAR RFC 9126, JARM, Encrypted ID tokens) |
| **Consent Architecture** | Binary consent (Granted / Revoked at TPP entity level) | Granular consent clusters (ReadAccountsDetail, ReadBalances, ReadTransactions) | Purpose-bound, time-delimited, frequency-capped JSON Consent Artefact | Granular consent clusters + Tiered accreditation (Unrestricted, Sponsored, CDR Rep) |
| **Data Intermediary Model** | Direct API (TPP connects directly to ASPSP API Gateway) | Direct API (TPP connects directly to Bank API Gateway via Directory) | Consent Manager / Account Aggregator (AA acts as a cryptographic 'blind pipe') | Direct API (Accredited Data Recipient ADR to Data Holder DH) |
| **API Technical Standards** | Berlin Group NextGenPSD2, STET (France), UK OBIE v3.1 | OBIE Read/Write Data API v3.1.x, Payment Initiation v3.1.x | ReBIT AA API Specifications v2.0 | Consumer Data Standards (CDS) API v1.x |
| **Payment Initiation Scope** | Yes (PISP mandate: Single immediate payments) | Yes (Comprehensive: Single immediate, scheduled, standing orders, bulk file) | No (Pure data-sharing framework; UPI handles payments separately) | Planned (Action Initiation phase under legal drafting) |
| **Fallback & Screen Scraping** | Dedicated interface required; Contingency fallback interface if SLA breached | Dedicated API interface mandated; Screen scraping strictly prohibited | Centralized registry API only; Screen scraping prohibited | Standardized API only; Screen scraping explicitly prohibited |

---

## 3. Deep-Dive Regime Analysis

### 3.1 European Union: PSD2 & Regulatory Technical Standards (RTS)
The Revised Payment Services Directive (Directive (EU) 2015/2366) established the legal right for European bank customers to use third-party providers. Under the RTS on Strong Customer Authentication and Common and Secure Communication (Regulation (EU) 2018/389):
- **SCA Enforcement**: Mandates two-factor authentication combining knowledge (password), possession (device/token), and inherence (biometrics), with strict exemptions for low-value payments (<€30) and trusted beneficiaries.
- **eIDAS Trust Framework**: Third-party providers must present Qualified Certificates for Electronic Signatures and Seals (eIDAS) issued by Qualified Trust Service Providers (QTSPs).
- **Implementation Variance**: PSD2 did not mandate a single technical standard, causing ecosystem fragmentation between Berlin Group, STET, and national adaptations.

### 3.2 United Kingdom: The CMA Order & OBIE
Following the CMA's retail banking market investigation, the UK established the Open Banking Implementation Entity (OBIE) to enforce standards on the nine largest banks (CMA9):
- **Read/Write v3.1.x**: Standardized OpenAPI 3.0 specifications with rich resource models for accounts, balances, transactions, beneficiaries, and recurring payments.
- **Centralized Directory**: Operates a centralized trust registry managing software statements, certificate generation, and automated validation.
- **Customer Experience Guidelines (CEG)**: Comprehensive UX mandates ensuring non-discriminatory consent flows, frictionless bank redirects, and transparent account selection.

### 3.3 India: The Account Aggregator (AA) Framework
Operationalized under RBI master directives and the Sahamati alliance, the Indian framework represents a consent-mediated intermediary architecture:
- **Blind Pipe Design**: The Account Aggregator acts solely as a consent manager and routing pipe. Financial data transferred between Financial Information Providers (FIPs) and Financial Information Users (FIUs) is encrypted end-to-end using ephemeral Diffie-Hellman keys. The AA cannot decrypt or store financial records.
- **Consent Artefact**: A tamper-evident JSON object digitally signed by the AA containing explicit parameters: `ConsentMode` (VIEW/STORE), `FetchType` (ONETIME/PERIODIC), `DataLife` (duration FIU may retain records), and `DataFilter` (date bounds).
- **Cross-Sector Scope**: Encompasses banking, equity depository accounts, insurance policies, and tax data.

### 3.4 Australia: Consumer Data Right (CDR)
Governed by Part IVD of the Competition and Consumer Act 2010 and administered by the ACCC:
- **Technical Rigor**: First jurisdiction to mandate full FAPI 1.0 Advanced compliance across all banking interfaces.
- **Tiered Accreditation**: Introduces granular tiers allowing fintechs to participate as unrestricted accredited data recipients, sponsored recipients, or CDR representatives.
- **Extensibility**: Architected from inception to expand beyond banking into energy, telecommunications, and digital finance.

---

## 4. Architectural Synthesis for Meridian Commercial Bank

To achieve full compliance across global markets while ensuring a future-proof foundation, Meridian Bank adopts an **Inclusive Architecture**:
1. **Security Layer**: Mandate **FAPI 1.0 Advanced** (mTLS, PKCE, PAR, and JARM), satisfying UK OBIE v3.1, Australia CDR, and exceeding PSD2 baseline requirements.
2. **Consent Data Model**: Implement granular, purpose-bound consent resources incorporating Sahamati-style `DataLife` and UK OBIE permission clusters.
3. **API Contracts**: Standardize on **OpenAPI 3.0.3** partitioned by domain, avoiding monolithic specifications.
4. **Transport Security**: TLS 1.3 with strict cipher suites and automated regulatory directory validation.
