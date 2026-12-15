import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Literal
from fastapi import FastAPI, Header, HTTPException, Security, Depends
from fastapi.responses import FileResponse
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel, Field

app = FastAPI(
    title="AfriPay Connect API",
    description="Unified Pan-African Payment Orchestration Prototype for KAMA (Track 1A: EAG-03)",
    version="1.1.0",
)

# --- Security Configuration ---
API_KEY_NAME = "X-API-Key"
DEMO_API_KEY = "kama-eag-03-secret-key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != DEMO_API_KEY:
        raise HTTPException(status_code=403, detail="Invalid or missing API Key")
    return api_key

# --- Database Setup ---
DB_NAME = "afripay_ledger.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id TEXT PRIMARY KEY,
                idempotency_key TEXT UNIQUE,
                sender_currency TEXT,
                receiver_currency TEXT,
                source_amount REAL,
                exchange_rate REAL,
                settled_amount REAL,
                total_fee REAL,
                eag_revenue_share REAL,
                afripay_revenue_share REAL,
                status TEXT,
                created_at TEXT
            )
        """)

init_db()

# --- Simulated FX Rates (Base: 1 USD) ---
FX_RATES_TO_USD = {
    "USD": 1.0,
    "ETB": 125.0,
    "KES": 129.0,
    "NGN": 1600.0,
}

# --- Request & Response Models ---
SupportedCurrency = Literal["ETB", "KES", "NGN", "USD"]

class TransferRequest(BaseModel):
    sender_currency: SupportedCurrency
    receiver_currency: SupportedCurrency
    amount: float = Field(..., gt=0, description="Amount in sender currency")
    merchant_reference: str = Field(..., min_length=3, max_length=50)

# --- Endpoints ---
@app.get("/")
def serve_app():
    return FileResponse("statics/index.html")

@app.post("/api/v1/transfer", dependencies=[Depends(verify_api_key)])
def process_transfer(
    payload: TransferRequest,
    idempotency_key: str = Header(..., description="Unique key to prevent duplicate transfers")
):
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # 1. Check Idempotency (Return existing record if already processed)
        cursor.execute("SELECT * FROM transactions WHERE idempotency_key = ?", (idempotency_key,))
        existing = cursor.fetchone()
        if existing:
            return {"message": "Idempotent replay: transaction already processed", "data": dict(existing)}

        # 2. Calculate FX Conversion
        usd_value = payload.amount / FX_RATES_TO_USD[payload.sender_currency]
        exchange_rate = FX_RATES_TO_USD[payload.receiver_currency] / FX_RATES_TO_USD[payload.sender_currency]
        gross_target_amount = usd_value * FX_RATES_TO_USD[payload.receiver_currency]

        # 3. Calculate 2% Fee & Revenue Split (35% Ethiopian Airlines / 65% AfriPay)
        total_fee = round(gross_target_amount * 0.02, 2)
        settled_amount = round(gross_target_amount - total_fee, 2)
        eag_share = round(total_fee * 0.35, 2)
        afripay_share = round(total_fee * 0.65, 2)

        tx_id = f"AFP-{uuid.uuid4().hex[:10].upper()}"
        timestamp = datetime.now(timezone.utc).isoformat()

        # 4. Save to SQLite Ledger
        cursor.execute("""
            INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            tx_id, idempotency_key, payload.sender_currency, payload.receiver_currency,
            payload.amount, round(exchange_rate, 6), settled_amount, total_fee,
            eag_share, afripay_share, "SETTLED", timestamp
        ))
        conn.commit()

        return {
            "status": "success",
            "transaction_id": tx_id,
            "settlement": {
                "source": f"{payload.amount} {payload.sender_currency}",
                "settled": f"{settled_amount} {payload.receiver_currency}",
                "exchange_rate": round(exchange_rate, 6)
            },
            "revenue_split": {
                "total_fee": f"{total_fee} {payload.receiver_currency}",
                "ethiopian_airlines_35_pct": f"{eag_share} {payload.receiver_currency}",
                "afripay_connect_65_pct": f"{afripay_share} {payload.receiver_currency}"
            },
            "timestamp": timestamp
        }

@app.get("/api/v1/transactions", dependencies=[Depends(verify_api_key)])
def get_transactions():
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM transactions ORDER BY created_at DESC").fetchall()
        return {"count": len(rows), "transactions": [dict(row) for row in rows]}
