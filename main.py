from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import sqlite3
import uuid
import os
import uvicorn

app = FastAPI(
    title="Wahid API — Unified Pan-African Payment Network",
    description="One API, One Africa: Unified Pan-African Payment Orchestration powered by Ethiopian Airlines Network",
    version="1.4.1"
)

def init_db():
    conn = sqlite3.connect("afripay_ledger.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id TEXT PRIMARY KEY,
            idempotency_key TEXT,
            merchant_reference TEXT,
            timestamp TEXT,
            sender_currency TEXT,
            receiver_currency TEXT,
            amount REAL,
            total_fee REAL,
            eag_share REAL,
            afripay_share REAL,
            delivered_amount REAL,
            status TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

FX_RATES = {
    ("ETB", "KES"): 1.05,
    ("ETB", "NGN"): 12.50,
    ("KES", "ETB"): 0.95,
    ("NGN", "ETB"): 0.08
}

class TransferRequest(BaseModel):
    sender_currency: str
    receiver_currency: str
    amount: float
    merchant_reference: Optional[str] = "DIRECT-MERCHANT"

@app.get("/")
def serve_web_app():
    if os.path.exists("index.html"):
        return FileResponse("index.html")
    return {
        "status": "Online",
        "brand": "Wahid (ዋሕድ) — One API, One Africa",
        "database": "SQLite Persistent Ledger Connected",
        "partner_infrastructure": "Ethiopian Airlines Group (EAG) Continental Rails"
    }

@app.post("/api/v1/transfer")
def create_cross_border_payment(
    payment: TransferRequest,
    x_api_key: Optional[str] = Header(default="kama-eag-03-secret-key"),
    idempotency_key: Optional[str] = Header(default=None)
):
    if payment.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero.")

    pair = (payment.sender_currency.upper(), payment.receiver_currency.upper())
    if pair not in FX_RATES:
        raise HTTPException(status_code=400, detail=f"Unsupported currency pair: {pair[0]} to {pair[1]}")

    rate = FX_RATES[pair]
    fee = round(payment.amount * 0.02, 2)
    net_amount = payment.amount - fee
    delivered = round(net_amount * rate, 2)

    eag_share = round(fee * 0.35, 2)
    wahid_share = round(fee * 0.65, 2)

    tx_id = f"WHD-{uuid.uuid4().hex[:8].upper()}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect("afripay_ledger.db")
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        tx_id,
        idempotency_key or tx_id,
        payment.merchant_reference,
        now_str,
        pair[0],
        pair[1],
        payment.amount,
        fee,
        eag_share,
        wahid_share,
        delivered,
        "success"
    ))
    conn.commit()
    conn.close()

    return {
        "status": "success",
        "platform": "Wahid Pan-African API",
        "transaction_id": tx_id,
        "merchant_reference": payment.merchant_reference,
        "timestamp": now_str,
        "sent_amount": f"{payment.amount} {pair[0]}",
        "total_fee": f"{fee} {pair[0]}",
        "revenue_split": {
            "ethiopian_airlines_share": f"{eag_share} {pair[0]}",
            "afripay_connect_share": f"{wahid_share} {pair[0]}"
        },
        "delivered_amount": f"{delivered} {pair[1]}",
        "settlement_method": "EAG Local Ledger Netting"
    }

@app.get("/api/v1/transactions")
def get_all_transactions():
    conn = sqlite3.connect("afripay_ledger.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transactions")
    rows = cursor.fetchall()
    conn.close()

    records = [
        {
            "transaction_id": r[0],
            "merchant_reference": r[2],
            "timestamp": r[3],
            "sender_currency": r[4],
            "receiver_currency": r[5],
            "amount": r[6],
            "total_fee": r[7],
            "eag_share": r[8],
            "afripay_share": r[9],
            "delivered_amount": r[10],
            "status": r[11]
        }
        for r in rows
    ]

    return {
        "brand": "Wahid (ዋሕድ)",
        "total_transactions": len(records),
        "records": records
    }

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)


