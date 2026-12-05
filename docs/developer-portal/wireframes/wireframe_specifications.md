# Developer Portal UI Wireframe Specifications

This document outlines the visual layout, interaction paradigms, and component hierarchies for the six primary pages of the Meridian Commercial Bank Developer Portal.

---

## Wireframe 1: Landing Page (Homepage)
- **Top Navigation**: Meridian Bank Open Banking Logo, Nav Links (API Explorer, OAuth & FAPI, Quickstart, Error Taxonomy, Live Status, Gamified Challenge), Live Environment Health Badge ("Sandbox v3.1 Operational").
- **Hero Section**:
  - Regulatory Accreditation Capsules: UK OBIE v3.1, PSD2 RTS, ReBIT AA, Australia CDR.
  - Headline: "Next-Gen Open Banking API Gateway & Developer Portal".
  - Subhead: "Enterprise-grade financial APIs with sub-100ms latency, ironclad FAPI 1.0 Advanced security, and frictionless sandbox onboarding."
  - Primary CTAs: "🚀 Launch API Explorer", "🔑 Test Consent Journey", "🔄 Reset Sandbox".
- **Live Performance Metrics Banner**:
  - Availability SLA (99.985%), P95 Gateway Latency (<42ms), Mandatory Endpoints (21), Processed Requests Counter.
- **Value Proposition Grid**:
  - API-as-a-Product, FAPI 1.0 Advanced Security, Dynamic Mock Sandbox, Granular Consent State Machine.

---

## Wireframe 2: Self-Service TPP Registration & Onboarding
- **Layout**: 3-step progressive onboarding wizard:
  - Step 1: Organization Details (Legal Entity Name, Country, Regulatory Authority ID, e.g. FCA 900123).
  - Step 2: Technical Configuration (Client Name, Allowed Redirect URIs, Webhook Notification Endpoints).
  - Step 3: Certificate Provisioning (Upload X.509 Transport Certificate CSR or generate instant sandbox test keys).
- **Outcome**: Immediate issuance of `client_id`, sandbox API keys, and test user credentials within 10 minutes.

---

## Wireframe 3: Developer Dashboard & Analytics Console
- **Left Sidebar**: App Switcher, Credentials & Secrets, OAuth Scopes, Rate Quota Meters, Webhooks.
- **Main View**:
  - Active API Keys & Client Secret Manager (with one-click rotation and copy).
  - Quota Consumption Gauges: Accounts Tier (142 / 300 req/min), Payments Tier (12 / 60 req/min).
  - Real-Time Traffic Graph: Request throughput per minute broken down by endpoint category.
  - Active Consents Counter: Live count of customer consents bound to the TPP.

---

## Wireframe 4: Interactive 'Try-It' API Explorer
- **Two-Column IDE Layout**:
  - Left Panel: Categorized Endpoint Tree (Consent Management, Accounts & Balances, Payment Initiation, Event Notifications) with HTTP Method badges (GET, POST, DELETE).
  - Right Panel:
    - Interactive Request Bar: HTTP verb, URL path, "Send Request" trigger button.
    - Parameter Editor: Input fields for headers (`x-fapi-financial-id`, `x-idempotency-key`, `Authorization`) and JSON request body editor.
    - Error Simulation Hook: Dropdown allowing developers to inject simulated 401, 403, 429, or 500 errors.
    - Live Response Panel: Displays HTTP status code badge, latency timer in milliseconds, headers inspector, and formatted JSON body.

---

## Wireframe 5: Getting Started Guide Page
- **Step-by-Step Flow**:
  - Step 1: Create Consent Resource.
  - Step 2: Execute PAR & Customer SCA Screen.
  - Step 3: Exchange Authorization Code with PKCE.
  - Step 4: Call Protected Resource (`GET /v3.1/accounts`).
- **Interactive Code Tabs**: Synchronized tab switcher across Python (Requests), Node.js (Axios), Java 17 (HttpClient), and cURL with instant "Copy Snippet" functionality.

---

## Wireframe 6: Real-Time Status & SLA Health Page
- **Header**: Live Operational State ("All Open Banking Systems Operational").
- **Key Health Gauges**:
  - Availability SLA (99.985% vs Mandated >=99.5%).
  - Egress Latency P95 (42.8ms vs Mandated <=1,500ms).
  - Gateway Error Rate (0.02% vs Mandated <=0.5%).
- **Component Status Grid**:
  - Ingress Gateway (Operational), FAPI Auth Server (Operational), Consent Datastore (Operational), Temenos Core Connector (Operational), UK Faster Payments Switch (Operational).
- **Incident & Maintenance Log**: Calendar of scheduled maintenance windows and past post-incident reports.
