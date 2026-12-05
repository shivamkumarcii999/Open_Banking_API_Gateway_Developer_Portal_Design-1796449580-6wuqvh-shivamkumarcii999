# Meridian Bank: Sandbox Synthetic Data Model Specification

## 1. Overview & Test Personas

The Meridian Sandbox is pre-populated with realistic synthetic customer profiles, accounts, and historical financial data, providing developers with edge cases to test their personal finance, credit underwriting, or payment initiation applications.

### Primary Test Personas
1. **Priya Mehta (Retail Consumer)**
   - Core Accounts: Premier Checking (`acc-8921-prod-01`) in GBP, High-Yield Savings (`acc-8921-prod-02`) in GBP, Infinite Rewards Credit Card (`acc-8921-prod-04`) in USD.
   - Behavior: Active daily transactions (Sainsbury's, Pret A Manger, Spotify, monthly salary, rent payments, British Gas direct debit).
2. **TechNova Solutions Ltd (Corporate SME Client)**
   - Core Account: Euro Operating Commercial Account (`acc-8921-prod-03`) in EUR.
   - Behavior: Large B2B vendor payments and incoming client settlements.

---

## 2. Test Account Profiles

| Account ID | Currency | Type | SubType | Sort Code / IBAN | Nickname | Initial Balance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `acc-8921-prod-01` | GBP | Personal | CurrentAccount | Sort Code: `204514`<br/>Acc: `98471203` | Premier Checking Account | £14,820.50 |
| `acc-8921-prod-02` | GBP | Personal | Savings | Sort Code: `204514`<br/>Acc: `98471299` | High Yield Platinum Savings | £85,400.00 |
| `acc-8921-prod-03` | EUR | Business | CurrentAccount | IBAN: `DE89370400440532013000` | Euro Commercial Operating | €124,500.75 |
| `acc-8921-prod-04` | USD | Personal | CreditCard | PAN: `4532XXXXXXXX8819` | Infinite Rewards Card | -$2,450.20 |

---

## 3. Sample Beneficiaries, Standing Orders & Direct Debits

### Beneficiaries
- **Apartment Rent**: High Street Properties Ltd (`400512-11883344`, Ref: `Apartment Rent`)
- **Savings Transfer**: Priya Mehta Savings (`204514-98471299`, Ref: `Monthly Savings`)

### Standing Orders
- **Monthly Rent**: £1,250.00 to High Street Properties on the 1st of every month.

### Direct Debit Mandates
- **British Gas Energy**: Mandate `MNDT-BRITISH-GAS-9921` (Active, last payment £86.40).
- **London Borough Council**: Mandate `MNDT-COUNCIL-TAX-LON` (Active, last payment £145.00).
