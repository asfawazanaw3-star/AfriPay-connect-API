# AfriPay-connect-API
Unified Pan-African Payment Orchestration API Prototype for KAMA Startup Challenge (Ethiopian Airlines Track)
# AfriPay Connect API (Prototype)
**Applicant:** Asfaw Azanaw Gebremichel  
**Challenge:** KAMA Startup Program - Ethiopian Airlines Group (Track 1A: EAG · 03)

## Overview
AfriPay Connect is a unified Pan-African Payment Orchestration REST API built with **Python (FastAPI)** and **SQLite**. It enables African SMEs, e-commerce platforms, and partner airlines to collect and settle cross-border payments in local currencies (ETB, KES, NGN) by leveraging Ethiopian Airlines' existing continental banking and mobile money infrastructure.

## Key Features Implemented in Prototype (`main.py`)
- **Cross-Border Payment Processing (`POST /api/v1/transfer`):** Automated currency conversion and local-to-local settlement simulation.
- **Automated Revenue Split:** Calculates the 2% transaction fee and splits revenue between Ethiopian Airlines Group (35%) and AfriPay Connect (65%).
- **Persistent SQLite Ledger (`GET /api/v1/transactions`):** Stores and retrieves all cross-border payment records.
## Quick Start & Testing

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the API server:**
   ```bash
   uvicorn main:app --reload
   ```

3. **Test via Interactive Docs:**
   Open `http://127.0.0` in your browser.
   - Click **Authorize** and enter the demo API key: `kama-eag-03-secret-key`
   - Test `POST /api/v1/transfer` with any unique string in the `idempotency-key` header (e.g., `tx-001`).
