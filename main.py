from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import sqlite3
import uuid
import uvicorn

app = FastAPI(
    title="AfriPay Connect API (With SQLite Ledger)",
    description="Unified Pan-African Payment Orchestration API powered by Ethiopian Airlines Network",
    version="1.1.0"
)

def init_db():
    conn = sqlite3.connect("afripay_ledger.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id TEXT PRIMARY KEY,
            timestamp TEXT,
            sender TEXT,
            receiver TEXT,
            sent_amount_etb REAL,
            total_fee_etb REAL,
            eag_share_etb REAL,
            afripay_share_etb REAL,
            delivered_amount TEXT,
            status TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

FX_RATES = {
    "ETB_TO_KES": 1.05,
    "ETB_TO_NGN": 12.50,
    "KES_TO_ETB": 0.95
}

class PaymentRequest(BaseModel):
    sender_name: str
    sender_country: str
    sender_channel: str
    receiver_name: str
    receiver_country: str
    receiver_channel: str
    amount_etb: float

@app.get("/")
def home():
    return {
        "status": "Online",
        "database": "SQLite Persistent Ledger Connected",
        "platform": "AfriPay Connect Pan-African API",
        "partner_infrastructure": "Ethiopian Airlines Group (EAG) Continental Rails"
    }

@app.post("/api/v1/transfer")
def create_cross_border_payment(payment: PaymentRequest):
    if payment.amount_etb <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero.")

    if payment.receiver_country.lower() == "kenya":
        rate = FX_RATES["ETB_TO_KES"]
        target_currency = "KES"
    elif payment.receiver_country.lower() == "nigeria":
        rate = FX_RATES["ETB_TO_NGN"]
        target_currency = "NGN"
    else:
        raise HTTPException(status_code=400, detail="Supported pilot countries: Kenya, Nigeria")

    fee_etb = round(payment.amount_etb * 0.02, 2)
    net_etb = payment.amount_etb - fee_etb
    converted_amount = round(net_etb * rate, 2)

    eag_share = round(fee_etb * 0.35, 2)
    afripay_share = round(fee_etb * 0.65, 2)

    tx_id = f"AFP-{uuid.uuid4().hex[:8].upper()}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sender_info = f"{payment.sender_name} ({payment.sender_country} - {payment.sender_channel})"
    receiver_info = f"{payment.receiver_name} ({payment.receiver_country} - {payment.receiver_channel})"
    delivered_str = f"{converted_amount} {target_currency}"

    conn = sqlite3.connect("afripay_ledger.db")
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (tx_id, now_str, sender_info, receiver_info, payment.amount_etb, fee_etb, eag_share, afripay_share, delivered_str, "COMPLETED"))
    conn.commit()
    conn.close()

    return {
        "transaction_id": tx_id,
        "timestamp": now_str,
        "sender": sender_info,
        "receiver": receiver_info,
        "sent_amount_etb": payment.amount_etb,
        "total_fee_etb": fee_etb,
        "revenue_split": {
            "ethiopian_airlines_share_etb": eag_share,
            "afripay_connect_share_etb": afripay_share
        },
        "delivered_amount": delivered_str,
        "status": "COMPLETED (Saved to Ledger)"
    }

@app.get("/api/v1/transactions")
def get_all_transactions():
    conn = sqlite3.connect("afripay_ledger.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transactions")
    rows = cursor.fetchall()
    conn.close()

    records = []
    for r in rows:
        records.append({
            "transaction_id": r[0],
            "timestamp": r[1],
            "sender": r[2],
            "receiver": r[3],
            "sent_amount_etb": r[4],
            "total_fee_etb": r[5],
            "eag_share_etb": r[6],
            "afripay_share_etb": r[7],
            "delivered_amount": r[8],
            "status": r[9]
        })

    return {
        "total_transactions": len(records),
        "records": records
    }

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
