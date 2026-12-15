from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_serve_web_app():
    response = client.get("/")
    assert response.status_code == 200
    assert "AfriPay Connect" in response.text

def test_transfer_and_revenue_split():
    headers = {"X-API-Key": "kama-eag-03-secret-key", "idempotency-key": "test-tx-100"}
    payload = {
        "sender_currency": "ETB",
        "receiver_currency": "KES",
        "amount": 1000,
        "merchant_reference": "ET-AIR-01"
    }
    response = client.post("/api/v1/transfer", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "transaction_id" in data
